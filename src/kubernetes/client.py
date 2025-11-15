"""Kubernetes client wrapper using kubernetes Python client"""
from kubernetes import client, config
from kubernetes.client.rest import ApiException
from typing import List, Dict, Optional, Any, Tuple
import yaml
import os
from src.config import settings
from src.utils.logger import setup_logger
from src.models.schemas import PodInfo, ConfigMapInfo

logger = setup_logger(__name__)


class KubernetesClient:
    """Wrapper class for Kubernetes API client operations"""
    
    def __init__(self, kubeconfig_path: Optional[str] = None):
        """Initialize Kubernetes client
        
        Args:
            kubeconfig_path: Path to kubeconfig file. If None, will use:
                1. KUBECONFIG environment variable
                2. ~/.kube/config (default location)
                3. In-cluster config (if running in Kubernetes)
        """
        try:
            # Store kubeconfig path for later use
            if kubeconfig_path:
                self._kubeconfig_path = kubeconfig_path
                logger.info(f"Loading kubeconfig from specified path: {kubeconfig_path}")
                config.load_kube_config(config_file=kubeconfig_path)
            else:
                # Try to detect kubeconfig path
                from src.utils.kubeconfig_detector import detect_kubeconfig_path
                detected_path = detect_kubeconfig_path()
                self._kubeconfig_path = detected_path
                
                # Try to load from default location or in-cluster config
                # The kubernetes client library automatically checks:
                # 1. KUBECONFIG environment variable
                # 2. ~/.kube/config
                # 3. In-cluster config
                try:
                    logger.info("Loading kubeconfig from default location or KUBECONFIG env var")
                    config.load_kube_config()
                except Exception as e:
                    logger.info(f"Default kubeconfig load failed ({e}), trying in-cluster config")
                    try:
                        config.load_incluster_config()
                        logger.info("Using in-cluster Kubernetes configuration")
                        # In-cluster means no kubeconfig file
                        self._kubeconfig_path = None
                    except Exception as e2:
                        logger.error(f"Failed to load in-cluster config: {e2}")
                        raise
            
            self.core_v1 = client.CoreV1Api()
            self.apps_v1 = client.AppsV1Api()
            logger.info("Kubernetes client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Kubernetes client: {e}")
            raise
    
    def get_pods(self, namespace: Optional[str] = None, 
                 environment: Optional[str] = None) -> List[PodInfo]:
        """Get all pods in namespace or across all namespaces"""
        pods_info = []
        try:
            if namespace:
                pods = self.core_v1.list_namespaced_pod(namespace=namespace)
            else:
                pods = self.core_v1.list_pod_for_all_namespaces()
            
            for pod in pods.items:
                # Extract version from labels or image tag
                version = None
                if pod.metadata.labels:
                    version = pod.metadata.labels.get('version') or \
                             pod.metadata.labels.get('app.kubernetes.io/version')
                
                # Extract image name
                image = None
                if pod.spec.containers:
                    image = pod.spec.containers[0].image
                    if not version and image:
                        # Try to extract version from image tag
                        if ':' in image:
                            version = image.split(':')[-1]
                
                # Determine environment from namespace or labels
                env = environment
                if not env and pod.metadata.namespace:
                    env = self._extract_environment_from_namespace(pod.metadata.namespace)
                
                pod_info = PodInfo(
                    name=pod.metadata.name,
                    namespace=pod.metadata.namespace,
                    status=pod.status.phase,
                    version=version,
                    image=image,
                    environment=env,
                    labels=pod.metadata.labels or {}
                )
                pods_info.append(pod_info)
        
        except ApiException as e:
            logger.error(f"API exception while fetching pods: {e}")
            raise
        
        return pods_info
    
    def get_configmaps(self, namespace: Optional[str] = None,
                      environment: Optional[str] = None) -> List[ConfigMapInfo]:
        """Get all configmaps in namespace or across all namespaces"""
        configmaps_info = []
        try:
            if namespace:
                configmaps = self.core_v1.list_namespaced_config_map(namespace=namespace)
            else:
                configmaps = self.core_v1.list_config_map_for_all_namespaces()
            
            for cm in configmaps.items:
                # Check for telemetry flags
                has_telemetry = False
                if cm.data:
                    telemetry_keys = ['telemetry', 'TELEMETRY', 'enable_telemetry', 'ENABLE_TELEMETRY']
                    has_telemetry = any(key in str(cm.data).lower() for key in telemetry_keys)
                
                env = environment
                if not env and cm.metadata.namespace:
                    env = self._extract_environment_from_namespace(cm.metadata.namespace)
                
                configmap_info = ConfigMapInfo(
                    name=cm.metadata.name,
                    namespace=cm.metadata.namespace,
                    environment=env,
                    data=cm.data or {},
                    has_telemetry=has_telemetry
                )
                configmaps_info.append(configmap_info)
        
        except ApiException as e:
            logger.error(f"API exception while fetching configmaps: {e}")
            raise
        
        return configmaps_info
    
    def _filter_allowed_clusters(self, contexts: List[str]) -> List[str]:
        """Filter contexts to only include allowed clusters (prod and QAT by default).
        Matching is case-insensitive.
        
        Args:
            contexts: List of context/cluster names
            
        Returns:
            Filtered list of contexts that match allowed clusters
        """
        allowed = settings.allowed_clusters
        if not allowed:
            # If no restrictions, return all
            return contexts
        
        # Case-insensitive matching
        allowed_lower = [c.lower() for c in allowed]
        filtered = []
        for context in contexts:
            context_lower = context.lower()
            # Check if context name contains any allowed cluster name
            if any(allowed_cluster in context_lower for allowed_cluster in allowed_lower):
                filtered.append(context)
        
        return filtered
    
    def get_pods_by_environment(self, environment: str) -> List[PodInfo]:
        """Get pods filtered by environment. Searches current cluster first, then allowed clusters (prod, qat) if not found."""
        # First, try current cluster
        all_pods = self.get_pods()
        filtered_pods = [pod for pod in all_pods if pod.environment and pod.environment.lower() == environment.lower()]
        
        # If found in current cluster, return them
        if filtered_pods:
            return filtered_pods
        
        # If not found, search across allowed clusters only
        logger.info(f"Environment '{environment}' not found in current cluster, searching in allowed clusters: {settings.allowed_clusters}")
        clusters_info = self.get_clusters_info()
        all_contexts = clusters_info.get('contexts', [])
        contexts = self._filter_allowed_clusters(all_contexts)
        
        if not contexts:
            logger.warning(f"No allowed clusters found. Allowed clusters: {settings.allowed_clusters}, Available contexts: {all_contexts}")
        
        for context_name in contexts:
            try:
                pods = self.get_pods_from_context(context_name, environment)
                if pods:
                    logger.info(f"Found environment '{environment}' in cluster '{context_name}'")
                    return pods
            except Exception as e:
                logger.warning(f"Error querying context {context_name} for environment {environment}: {e}")
                continue
        
        # Not found in any allowed cluster
        return []
    
    def get_pods_from_context(self, context_name: str, environment: Optional[str] = None) -> List[PodInfo]:
        """Get pods from a specific Kubernetes context/cluster.
        
        Args:
            context_name: Name of the context to query
            environment: Optional environment filter
        
        Returns:
            List of PodInfo objects from that context
        """
        try:
            # Get kubeconfig path
            kubeconfig_path = None
            if hasattr(self, '_kubeconfig_path') and self._kubeconfig_path:
                kubeconfig_path = self._kubeconfig_path
            else:
                from src.utils.kubeconfig_detector import detect_kubeconfig_path
                kubeconfig_path = detect_kubeconfig_path()
            
            if not kubeconfig_path or not os.path.exists(kubeconfig_path):
                return []
            
            # Load the specific context
            config.load_kube_config(config_file=kubeconfig_path, context=context_name)
            
            # Create a temporary client for this context
            temp_core_v1 = client.CoreV1Api()
            
            # Get pods from this context
            pods_info = []
            try:
                pods = temp_core_v1.list_pod_for_all_namespaces()
                
                for pod in pods.items:
                    # Extract version from labels or image tag
                    version = None
                    if pod.metadata.labels:
                        version = pod.metadata.labels.get('version') or \
                                 pod.metadata.labels.get('app.kubernetes.io/version')
                    
                    # Extract image name
                    image = None
                    if pod.spec.containers:
                        image = pod.spec.containers[0].image
                        if not version and image:
                            if ':' in image:
                                version = image.split(':')[-1]
                    
                    # Determine environment from namespace
                    env = environment
                    if not env and pod.metadata.namespace:
                        env = self._extract_environment_from_namespace(pod.metadata.namespace)
                    
                    # Filter by environment if specified
                    if environment and env and env.lower() != environment.lower():
                        continue
                    
                    pod_info = PodInfo(
                        name=pod.metadata.name,
                        namespace=pod.metadata.namespace,
                        status=pod.status.phase,
                        version=version,
                        image=image,
                        environment=env,
                        labels=pod.metadata.labels or {}
                    )
                    pods_info.append(pod_info)
            except Exception as e:
                logger.warning(f"Error querying pods from context {context_name}: {e}")
            
            # Restore original context and reinitialize API clients
            try:
                if hasattr(self, '_kubeconfig_path') and self._kubeconfig_path:
                    config.load_kube_config(config_file=self._kubeconfig_path)
                else:
                    config.load_kube_config()
                # Reinitialize API clients to use restored context
                self.core_v1 = client.CoreV1Api()
                self.apps_v1 = client.AppsV1Api()
            except Exception as restore_error:
                logger.warning(f"Error restoring original context: {restore_error}")
            
            return pods_info
        except Exception as e:
            logger.error(f"Error getting pods from context {context_name}: {e}")
            return []
    
    def get_configmaps_by_environment(self, environment: str) -> List[ConfigMapInfo]:
        """Get configmaps filtered by environment. Searches current cluster first, then all clusters if not found."""
        # First, try current cluster
        all_configmaps = self.get_configmaps()
        filtered_configmaps = [cm for cm in all_configmaps if cm.environment and cm.environment.lower() == environment.lower()]
        
        # If found in current cluster, return them
        if filtered_configmaps:
            return filtered_configmaps
        
        # If not found, search across allowed clusters only
        logger.info(f"Environment '{environment}' not found in current cluster for configmaps, searching in allowed clusters: {settings.allowed_clusters}")
        clusters_info = self.get_clusters_info()
        all_contexts = clusters_info.get('contexts', [])
        contexts = self._filter_allowed_clusters(all_contexts)
        
        for context_name in contexts:
            try:
                configmaps = self.get_configmaps_from_context(context_name, environment)
                if configmaps:
                    logger.info(f"Found environment '{environment}' configmaps in cluster '{context_name}'")
                    return configmaps
            except Exception as e:
                logger.warning(f"Error querying context {context_name} for configmaps in environment {environment}: {e}")
                continue
        
        # Not found in any cluster
        return []
    
    def get_configmaps_from_context(self, context_name: str, environment: Optional[str] = None) -> List[ConfigMapInfo]:
        """Get configmaps from a specific Kubernetes context/cluster.
        
        Args:
            context_name: Name of the context to query
            environment: Optional environment filter
        
        Returns:
            List of ConfigMapInfo objects from that context
        """
        try:
            # Get kubeconfig path
            kubeconfig_path = None
            if hasattr(self, '_kubeconfig_path') and self._kubeconfig_path:
                kubeconfig_path = self._kubeconfig_path
            else:
                from src.utils.kubeconfig_detector import detect_kubeconfig_path
                kubeconfig_path = detect_kubeconfig_path()
            
            if not kubeconfig_path or not os.path.exists(kubeconfig_path):
                return []
            
            # Load the specific context
            config.load_kube_config(config_file=kubeconfig_path, context=context_name)
            
            # Create a temporary client for this context
            temp_core_v1 = client.CoreV1Api()
            
            # Get configmaps from this context
            configmaps_info = []
            try:
                configmaps = temp_core_v1.list_config_map_for_all_namespaces()
                
                for cm in configmaps.items:
                    # Check for telemetry flags
                    has_telemetry = False
                    if cm.data:
                        telemetry_keys = ['telemetry', 'TELEMETRY', 'enable_telemetry', 'ENABLE_TELEMETRY']
                        has_telemetry = any(key in str(cm.data).lower() for key in telemetry_keys)
                    
                    # Determine environment from namespace
                    env = environment
                    if not env and cm.metadata.namespace:
                        env = self._extract_environment_from_namespace(cm.metadata.namespace)
                    
                    # Filter by environment if specified
                    if environment and env and env.lower() != environment.lower():
                        continue
                    
                    configmap_info = ConfigMapInfo(
                        name=cm.metadata.name,
                        namespace=cm.metadata.namespace,
                        environment=env,
                        data=cm.data or {},
                        has_telemetry=has_telemetry
                    )
                    configmaps_info.append(configmap_info)
            except Exception as e:
                logger.warning(f"Error querying configmaps from context {context_name}: {e}")
            
            # Restore original context and reinitialize API clients
            try:
                if hasattr(self, '_kubeconfig_path') and self._kubeconfig_path:
                    config.load_kube_config(config_file=self._kubeconfig_path)
                else:
                    config.load_kube_config()
                # Reinitialize API clients to use restored context
                self.core_v1 = client.CoreV1Api()
                self.apps_v1 = client.AppsV1Api()
            except Exception as restore_error:
                logger.warning(f"Error restoring original context: {restore_error}")
            
            return configmaps_info
        except Exception as e:
            logger.error(f"Error getting configmaps from context {context_name}: {e}")
            return []
    
    def get_available_environments(self) -> List[str]:
        """Get list of all available environments found across all clusters.
        Returns only actual environment names (extracted from namespaces), not context names.
        """
        environments = set()
        
        # Get environments from current cluster
        all_pods = self.get_pods()
        all_configmaps = self.get_configmaps()
        
        for pod in all_pods:
            if pod.environment:
                environments.add(pod.environment.lower())
        
        for cm in all_configmaps:
            if cm.environment:
                environments.add(cm.environment.lower())
        
        # Also search across allowed clusters only
        clusters_info = self.get_clusters_info()
        all_contexts = clusters_info.get('contexts', [])
        contexts = self._filter_allowed_clusters(all_contexts)
        
        for context_name in contexts:
            try:
                context_envs = self.get_environments_by_context(context_name)
                # Only add valid environment names (not context names or URLs)
                for env in context_envs:
                    env_lower = env.lower()
                    # Filter out context names that look like URLs or paths
                    if not ('/' in env_lower and ':' in env_lower) and len(env_lower) < 50:
                        environments.add(env_lower)
            except Exception as e:
                logger.warning(f"Error getting environments from context {context_name}: {e}")
                continue
        
        # Filter out any remaining context-like names
        filtered = []
        for env in environments:
            # Skip if it looks like a context name (contains / and :, or is too long)
            if not ('/' in env and ':' in env) and len(env) < 50:
                filtered.append(env)
        
        return sorted(filtered)
    
    def get_clusters_info(self) -> Dict[str, Any]:
        """Get information about available clusters/contexts from kubeconfig.
        
        Returns:
            Dictionary with cluster information including count and list of contexts/clusters
        """
        try:
            # Get kubeconfig path
            kubeconfig_path = None
            if hasattr(self, '_kubeconfig_path') and self._kubeconfig_path:
                kubeconfig_path = self._kubeconfig_path
            else:
                from src.utils.kubeconfig_detector import detect_kubeconfig_path
                kubeconfig_path = detect_kubeconfig_path()
            
            # If in-cluster, return single cluster info
            if kubeconfig_path is None or os.path.exists("/var/run/secrets/kubernetes.io/serviceaccount/token"):
                return {
                    'count': 1,
                    'clusters': ['in-cluster'],
                    'contexts': ['in-cluster'],
                    'current_context': 'in-cluster',
                    'type': 'in-cluster'
                }
            
            # Read kubeconfig file
            if not os.path.exists(kubeconfig_path):
                return {
                    'count': 0,
                    'clusters': [],
                    'contexts': [],
                    'current_context': None,
                    'type': 'not_found',
                    'error': f'Kubeconfig file not found: {kubeconfig_path}'
                }
            
            with open(kubeconfig_path, 'r') as f:
                kubeconfig = yaml.safe_load(f)
            
            if not kubeconfig:
                return {
                    'count': 0,
                    'clusters': [],
                    'contexts': [],
                    'current_context': None,
                    'type': 'empty'
                }
            
            # Extract clusters and contexts
            clusters = []
            contexts = []
            current_context = kubeconfig.get('current-context', None)
            
            if 'clusters' in kubeconfig:
                clusters = [cluster.get('name', '') for cluster in kubeconfig['clusters'] if cluster.get('name')]
            
            if 'contexts' in kubeconfig:
                contexts = [ctx.get('name', '') for ctx in kubeconfig['contexts'] if ctx.get('name')]
            
            # Count unique clusters (contexts may reference the same cluster)
            unique_clusters = list(set(clusters)) if clusters else []
            
            return {
                'count': len(unique_clusters),
                'clusters': sorted(unique_clusters),
                'contexts': sorted(contexts),
                'current_context': current_context,
                'type': 'kubeconfig',
                'kubeconfig_path': kubeconfig_path
            }
        except Exception as e:
            logger.error(f"Error getting clusters info: {e}")
            return {
                'count': 0,
                'clusters': [],
                'contexts': [],
                'current_context': None,
                'type': 'error',
                'error': str(e)
            }
    
    def get_environments_by_context(self, context_name: str) -> List[str]:
        """Get available environments from a specific Kubernetes context/cluster.
        
        Args:
            context_name: Name of the context to query
        
        Returns:
            List of environment names found in that context
        """
        try:
            # Get kubeconfig path
            kubeconfig_path = None
            if hasattr(self, '_kubeconfig_path') and self._kubeconfig_path:
                kubeconfig_path = self._kubeconfig_path
            else:
                from src.utils.kubeconfig_detector import detect_kubeconfig_path
                kubeconfig_path = detect_kubeconfig_path()
            
            if not kubeconfig_path or not os.path.exists(kubeconfig_path):
                return []
            
            # Load the specific context
            config.load_kube_config(config_file=kubeconfig_path, context=context_name)
            
            # Create a temporary client for this context
            temp_core_v1 = client.CoreV1Api()
            temp_apps_v1 = client.AppsV1Api()
            
            # Get pods and configmaps from this context
            environments = set()
            
            try:
                # Get all pods
                pods = temp_core_v1.list_pod_for_all_namespaces()
                for pod in pods.items:
                    env = self._extract_environment_from_namespace(pod.metadata.namespace)
                    if env:
                        environments.add(env.lower())
                
                # Get all configmaps
                configmaps = temp_core_v1.list_config_map_for_all_namespaces()
                for cm in configmaps.items:
                    env = self._extract_environment_from_namespace(cm.metadata.namespace)
                    if env:
                        environments.add(env.lower())
            except Exception as e:
                logger.warning(f"Error querying context {context_name}: {e}")
            
            # Restore original context and reinitialize API clients
            try:
                if hasattr(self, '_kubeconfig_path') and self._kubeconfig_path:
                    config.load_kube_config(config_file=self._kubeconfig_path)
                else:
                    config.load_kube_config()
                # Reinitialize API clients to use restored context
                self.core_v1 = client.CoreV1Api()
                self.apps_v1 = client.AppsV1Api()
            except Exception as restore_error:
                logger.warning(f"Error restoring original context: {restore_error}")
            
            return sorted(list(environments))
        except Exception as e:
            logger.error(f"Error getting environments from context {context_name}: {e}")
            return []
    
    def find_environment_in_clusters(self, environment: str) -> Dict[str, Any]:
        """Find which cluster/context contains a specific environment.
        Only searches in allowed clusters (prod, qat by default).
        
        Args:
            environment: Environment name to search for
        
        Returns:
            Dictionary with cluster/context information where the environment was found
        """
        try:
            clusters_info = self.get_clusters_info()
            all_contexts = clusters_info.get('contexts', [])
            contexts = self._filter_allowed_clusters(all_contexts)
            
            if not contexts:
                return {
                    'found': False,
                    'environment': environment,
                    'contexts_checked': [],
                    'message': f'No allowed clusters found. Allowed: {settings.allowed_clusters}, Available: {all_contexts}'
                }
            
            found_contexts = []
            for context_name in contexts:
                envs = self.get_environments_by_context(context_name)
                if environment.lower() in [e.lower() for e in envs]:
                    found_contexts.append(context_name)
            
            return {
                'found': len(found_contexts) > 0,
                'environment': environment,
                'contexts': found_contexts,
                'all_contexts': all_contexts,
                'allowed_contexts': contexts,
                'contexts_checked': contexts
            }
        except Exception as e:
            logger.error(f"Error finding environment in clusters: {e}")
            return {
                'found': False,
                'environment': environment,
                'error': str(e)
            }
    
    def compare_versions_multi_cluster(self, *environments: str) -> List[Dict[str, Any]]:
        """Compare service versions across multiple environments that may be in different clusters.
        
        Args:
            *environments: Variable number of environment names to compare
        
        Returns:
            List of comparison dictionaries with service versions across all specified environments
        """
        if len(environments) < 2:
            raise ValueError("At least 2 environments are required for comparison")
        
        # Map each environment to its cluster/context
        env_to_context = {}
        for env in environments:
            env_info = self.find_environment_in_clusters(env)
            if env_info.get('found'):
                contexts = env_info.get('contexts', [])
                if contexts:
                    env_to_context[env] = contexts[0]  # Use first context found
                else:
                    env_to_context[env] = None
            else:
                env_to_context[env] = None
        
        # Check if all environments were found
        missing_envs = [env for env, ctx in env_to_context.items() if ctx is None]
        if missing_envs:
            clusters_info = self.get_clusters_info()
            all_contexts = clusters_info.get('contexts', [])
            allowed_contexts = self._filter_allowed_clusters(all_contexts)
            return {
                'error': f"ENVIRONMENT_NOT_FOUND: The following environment(s) were not found in any allowed cluster: {', '.join(missing_envs)}. Allowed clusters: {', '.join(allowed_contexts) if allowed_contexts else 'None'}. All available contexts: {', '.join(all_contexts) if all_contexts else 'None'}"
            }
        
        # Get pods from each environment's cluster
        env_pods = {}
        for env, context_name in env_to_context.items():
            try:
                # Load the context
                kubeconfig_path = self._kubeconfig_path if hasattr(self, '_kubeconfig_path') and self._kubeconfig_path else None
                if not kubeconfig_path:
                    from src.utils.kubeconfig_detector import detect_kubeconfig_path
                    kubeconfig_path = detect_kubeconfig_path()
                
                if kubeconfig_path:
                    config.load_kube_config(config_file=kubeconfig_path, context=context_name)
                else:
                    config.load_kube_config(context=context_name)
                
                # Get pods for this environment
                temp_core_v1 = client.CoreV1Api()
                pods = temp_core_v1.list_pod_for_all_namespaces()
                
                env_pods_list = []
                for pod in pods.items:
                    pod_env = self._extract_environment_from_namespace(pod.metadata.namespace)
                    if pod_env and pod_env.lower() == env.lower():
                        # Extract version from image or labels
                        version = None
                        if pod.spec.containers:
                            image = pod.spec.containers[0].image
                            if ':' in image:
                                version = image.split(':')[-1]
                        
                        env_pods_list.append({
                            'name': pod.metadata.name,
                            'namespace': pod.metadata.namespace,
                            'status': pod.status.phase,
                            'version': version,
                            'image': pod.spec.containers[0].image if pod.spec.containers else None,
                            'environment': pod_env,
                            'cluster': context_name
                        })
                
                env_pods[env] = env_pods_list
            except Exception as e:
                logger.error(f"Error getting pods from context {context_name} for environment {env}: {e}")
                env_pods[env] = []
        
        # Restore original context and reinitialize API clients
        try:
            if hasattr(self, '_kubeconfig_path') and self._kubeconfig_path:
                config.load_kube_config(config_file=self._kubeconfig_path)
            else:
                config.load_kube_config()
            # Reinitialize API clients to use restored context
            self.core_v1 = client.CoreV1Api()
            self.apps_v1 = client.AppsV1Api()
        except Exception as restore_error:
            logger.warning(f"Error restoring original context: {restore_error}")
        
        # Compare versions across environments
        all_services = {}
        for env, pods in env_pods.items():
            for pod in pods:
                service_name = pod.get('name', '').split('-')[0]  # Simple service name extraction
                if service_name not in all_services:
                    all_services[service_name] = {}
                all_services[service_name][env] = pod
        
        # Build comparison results
        comparisons = []
        for service_name, env_pod_map in all_services.items():
            versions = {}
            version_values = []
            
            for env in environments:
                pod = env_pod_map.get(env)
                version = pod.get('version') if pod else None
                versions[env] = version
                if version:
                    version_values.append(version)
            
            # Check for mismatches:
            # 1. Different versions across environments
            # 2. Service present in one environment but not in others (None/Not Present)
            is_mismatched = False
            mismatched_envs = []
            
            # Count how many environments have the service
            present_count = sum(1 for v in versions.values() if v is not None)
            absent_count = len(environments) - present_count
            
            # Mismatch if service is present in some but not all environments
            if present_count > 0 and absent_count > 0:
                is_mismatched = True
                # Mark environments where service is missing
                for env in environments:
                    if versions.get(env) is None:
                        mismatched_envs.append(env)
                # Also mark environments where service exists but others don't
                for env in environments:
                    if versions.get(env) is not None and env not in mismatched_envs:
                        mismatched_envs.append(env)
            # Mismatch if versions differ when service is present in multiple environments
            elif len(version_values) >= 2:
                unique_versions = set(version_values)
                if len(unique_versions) > 1:
                    is_mismatched = True
                    for env in environments:
                        if versions.get(env) and versions[env] not in [v for e, v in versions.items() if e != env and v]:
                            mismatched_envs.append(env)
            
            comparisons.append({
                'service_name': service_name,
                'versions': versions,
                'is_mismatched': is_mismatched,
                'mismatched_environments': mismatched_envs,
                'clusters': {env: env_to_context.get(env) for env in environments}
            })
        
        return comparisons
    
    def validate_environment(self, environment: str) -> Tuple[bool, List[str]]:
        """Validate if an environment exists and return available environments if not.
        
        Returns:
            Tuple of (exists: bool, available_environments: List[str])
        """
        available = self.get_available_environments()
        exists = environment.lower() in [env.lower() for env in available]
        return exists, available
    
    def compare_versions(self, *environments: str) -> List[Dict[str, Any]]:
        """Compare service versions across multiple environments.
        
        Args:
            *environments: Variable number of environment names to compare
        
        Returns:
            List of comparison dictionaries with service versions across all environments
        """
        if len(environments) < 2:
            raise ValueError("At least 2 environments are required for comparison")
        
        # Get pods for each environment
        env_pods = {}
        for env in environments:
            env_pods[env] = self.get_pods_by_environment(env)
        
        # Group by service name across all environments
        all_services = {}
        for env, pods in env_pods.items():
            for pod in pods:
                service_name = pod.labels.get('app') or pod.labels.get('app.kubernetes.io/name') or pod.name.split('-')[0]
                if service_name not in all_services:
                    all_services[service_name] = {}
                if env not in all_services[service_name] or not all_services[service_name][env].version:
                    all_services[service_name][env] = pod
        
        # Compare versions across environments
        comparisons = []
        for service_name, env_pod_map in all_services.items():
            versions = {}
            version_values = []
            
            # Collect versions for each environment
            for env in environments:
                pod = env_pod_map.get(env)
                version = pod.version if pod else None
                versions[env] = version
                if version:
                    version_values.append(version)
            
            # Check for mismatches:
            # 1. Different versions across environments
            # 2. Service present in one environment but not in others (None/Not Present)
            is_mismatched = False
            mismatched_envs = []
            
            # Count how many environments have the service
            present_count = sum(1 for v in versions.values() if v is not None)
            absent_count = len(environments) - present_count
            
            # Mismatch if service is present in some but not all environments
            if present_count > 0 and absent_count > 0:
                is_mismatched = True
                # Mark environments where service is missing
                for env in environments:
                    if versions.get(env) is None:
                        mismatched_envs.append(env)
                # Also mark environments where service exists but others don't
                for env in environments:
                    if versions.get(env) is not None and env not in mismatched_envs:
                        mismatched_envs.append(env)
            # Mismatch if versions differ when service is present in multiple environments
            elif len(version_values) >= 2:
                unique_versions = set(v for v in version_values if v)
                if len(unique_versions) > 1:
                    is_mismatched = True
                    # Find which environments have different versions
                    for env in environments:
                        if env in versions and versions[env]:
                            # Check if this version differs from others
                            other_versions = [v for e, v in versions.items() if e != env and v]
                            if other_versions and versions[env] not in other_versions:
                                mismatched_envs.append(env)
            
            comparisons.append({
                'service_name': service_name,
                'versions': {env: versions.get(env) for env in environments},
                'is_mismatched': is_mismatched,
                'mismatched_environments': mismatched_envs if is_mismatched else []
            })
        
        return comparisons
    
    def get_configmaps_missing_telemetry(self, environment: Optional[str] = None) -> List[ConfigMapInfo]:
        """Get configmaps that are missing telemetry flags"""
        if environment:
            configmaps = self.get_configmaps_by_environment(environment)
        else:
            configmaps = self.get_configmaps()
        
        return [cm for cm in configmaps if not cm.has_telemetry]
    
    def _extract_environment_from_namespace(self, namespace: str) -> Optional[str]:
        """Extract environment name from namespace.
        
        This method attempts to extract environment names from namespace patterns.
        It looks for common environment patterns but doesn't limit to specific names.
        """
        namespace_lower = namespace.lower()
        
        # Common environment patterns (case-insensitive matching)
        # This is a heuristic - actual environment names can be anything
        common_patterns = ['qat', 'prod', 'production', 'pet', 'dev', 'development', 
                          'staging', 'stage', 'test', 'testing', 'uat', 'preprod']
        
        for pattern in common_patterns:
            if pattern in namespace_lower:
                return pattern
        
        # If no common pattern found, try to extract from namespace structure
        # e.g., "myapp-envname-region" -> "envname" (if envname matches a pattern)
        parts = namespace_lower.split('-')
        for part in parts:
            if part in common_patterns:
                return part
        
        # Return None if no environment can be determined
        # The system will still work, just without environment filtering
        return None


# Global Kubernetes client instance
_k8s_client: Optional[KubernetesClient] = None


def initialize_k8s_client(kubeconfig_path: Optional[str] = None) -> KubernetesClient:
    """Initialize the global Kubernetes client instance.
    
    Args:
        kubeconfig_path: Optional path to kubeconfig file
    
    Returns:
        KubernetesClient instance
    """
    global _k8s_client
    if _k8s_client is None:
        _k8s_client = KubernetesClient(kubeconfig_path=kubeconfig_path)
    return _k8s_client

