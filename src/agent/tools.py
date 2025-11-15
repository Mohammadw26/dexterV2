"""Tool definitions for the ReAct agent"""
from langchain_core.tools import tool
from typing import List, Dict, Optional, Any
from src.kubernetes.client import KubernetesClient, initialize_k8s_client
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


@tool
def get_pods(environment: Optional[str] = None, namespace: Optional[str] = None) -> str:
    """Get pods from Kubernetes cluster. 
    This tool automatically searches across all clusters if the environment is not found in the current cluster.
    
    Args:
        environment: Filter by environment name (any environment name)
        namespace: Filter by specific namespace
    
    Returns:
        JSON string with pod information. If environment doesn't exist, includes warning and available environments from all clusters.
    """
    try:
        client = initialize_k8s_client()
        if environment:
            # First check current cluster
            exists, available = client.validate_environment(environment)
            pods = client.get_pods_by_environment(environment)
            
            # If not found, get_pods_by_environment will search all clusters automatically
            # But we need to check if it was found in any cluster
            if len(pods) == 0:
                # Search across all clusters to get comprehensive available environments
                clusters_info = client.get_clusters_info()
                all_contexts = clusters_info.get('contexts', [])
                all_available = set(available) if available else set()
                
                # Get environments from allowed clusters only
                # Filter to only allowed clusters (prod, qat by default)
                from src.config import settings
                allowed = settings.allowed_clusters
                if allowed:
                    allowed_lower = [c.lower() for c in allowed]
                    allowed_contexts = [ctx for ctx in all_contexts if any(allowed_cluster in ctx.lower() for allowed_cluster in allowed_lower)]
                else:
                    allowed_contexts = all_contexts
                for context_name in allowed_contexts:
                    try:
                        context_envs = client.get_environments_by_context(context_name)
                        all_available.update(context_envs)
                    except Exception as e:
                        logger.warning(f"Error getting environments from context {context_name}: {e}")
                
                return f"ENVIRONMENT_NOT_FOUND: Environment '{environment}' does not exist in any cluster. Available environments: {', '.join(sorted(all_available)) if all_available else 'None found'}"
            elif not exists:
                # Found in another cluster but not in current - this is OK, pods were found
                pass
        else:
            pods = client.get_pods(namespace=namespace)
        
        result = [{
            'name': pod.name,
            'namespace': pod.namespace,
            'status': pod.status,
            'version': pod.version,
            'image': pod.image,
            'environment': pod.environment
        } for pod in pods]
        
        return str(result)
    except Exception as e:
        logger.error(f"Error in get_pods tool: {e}")
        return f"Error fetching pods: {str(e)}"


@tool
def get_configmaps(environment: Optional[str] = None, namespace: Optional[str] = None) -> str:
    """Get ConfigMaps from Kubernetes cluster.
    
    Args:
        environment: Filter by environment name (any environment name)
        namespace: Filter by specific namespace
    
    Returns:
        JSON string with ConfigMap information. If environment doesn't exist, includes warning and available environments.
    """
    try:
        client = initialize_k8s_client()
        if environment:
            # Validate environment exists
            exists, available = client.validate_environment(environment)
            configmaps = client.get_configmaps_by_environment(environment)
            
            if not exists and len(configmaps) == 0:
                return f"ENVIRONMENT_NOT_FOUND: Environment '{environment}' does not exist. Available environments: {', '.join(available) if available else 'None found'}"
            elif len(configmaps) == 0:
                return f"ENVIRONMENT_EMPTY: Environment '{environment}' exists but has no configmaps. Available environments: {', '.join(available) if available else 'None found'}"
        else:
            configmaps = client.get_configmaps(namespace=namespace)
        
        result = [{
            'name': cm.name,
            'namespace': cm.namespace,
            'environment': cm.environment,
            'has_telemetry': cm.has_telemetry,
            'data_keys': list(cm.data.keys()) if cm.data else []
        } for cm in configmaps]
        
        return str(result)
    except Exception as e:
        logger.error(f"Error in get_configmaps tool: {e}")
        return f"Error fetching configmaps: {str(e)}"


@tool
def compare_versions(environments: str) -> str:
    """Compare service versions across multiple environments.
    This tool can compare environments even if they are in different clusters.
    
    Args:
        environments: Comma-separated list of environment names to compare (e.g., "env1,env2" or "env1,env2,env3")
        Can also accept 2 or more environment names separated by commas
    
    Returns:
        JSON string with version comparison results across all specified environments.
        If any environment doesn't exist, includes warning and available environments from all clusters.
    """
    try:
        client = initialize_k8s_client()
        
        # Parse comma-separated environments
        env_list = [env.strip() for env in environments.split(',') if env.strip()]
        
        if len(env_list) < 2:
            return "Error: At least 2 environments are required for comparison. Provide comma-separated list like 'env1,env2' or 'env1,env2,env3'"
        
        # Validate ALL requested environments exist before comparing
        # This is critical - we must not compare if any environment is missing
        invalid_envs = []
        found_envs = []
        
        # First, check each requested environment
        for env in env_list:
            # Check if environment exists by trying to get pods
            exists, available = client.validate_environment(env)
            if exists:
                # Double-check by actually getting pods - if no pods/configmaps, it doesn't really exist
                pods = client.get_pods_by_environment(env)
                if len(pods) > 0:
                    found_envs.append(env)
                else:
                    invalid_envs.append(env)
            else:
                invalid_envs.append(env)
        
        # If some environments are not found in current cluster, search across all allowed clusters
        if invalid_envs:
            logger.info(f"Some environments not found in current cluster, searching across allowed clusters: {invalid_envs}")
            
            # Try to find missing environments in other allowed clusters
            for env in invalid_envs[:]:  # Use slice copy to modify during iteration
                env_info = client.find_environment_in_clusters(env)
                if env_info.get('found'):
                    # Verify it actually has resources
                    pods = client.get_pods_by_environment(env)
                    if len(pods) > 0:
                        found_envs.append(env)
                        invalid_envs.remove(env)
        
        # CRITICAL: If ANY requested environment is missing, return error immediately - DO NOT COMPARE
        if invalid_envs:
            # Get clean list of available environments (filter out context names)
            all_available = client.get_available_environments()
            # Filter out context names that look like cluster URLs or paths
            clean_available = [env for env in all_available if not ('/' in env and ':' in env) and len(env) < 50]
            return f"ENVIRONMENT_NOT_FOUND: The following environment(s) do not exist in any allowed cluster: {', '.join(invalid_envs)}. Available environments: {', '.join(sorted(clean_available)) if clean_available else 'None found'}"
        
        # Verify we have ALL requested environments (should always be true at this point, but double-check)
        if len(found_envs) < len(env_list):
            missing = [env for env in env_list if env not in found_envs]
            all_available = client.get_available_environments()
            clean_available = [env for env in all_available if not ('/' in env and ':' in env) and len(env) < 50]
            return f"ENVIRONMENT_NOT_FOUND: The following environment(s) do not exist: {', '.join(missing)}. Available environments: {', '.join(sorted(clean_available)) if clean_available else 'None found'}"
        
        # Check if we have at least 2 valid environments to compare
        if len(found_envs) < 2:
            return f"Error: Need at least 2 valid environments to compare. Found: {', '.join(found_envs) if found_envs else 'none'}"
        
        # Determine if we need multi-cluster comparison
        # If all environments were found in current cluster initially, use standard comparison
        all_in_current = all(env in found_envs and env not in invalid_envs for env in env_list)
        
        if all_in_current and len(invalid_envs) == 0:
            # All environments found in current cluster - use standard comparison
            comparisons = client.compare_versions(*env_list)
        else:
            # Need multi-cluster comparison
            try:
                comparisons = client.compare_versions_multi_cluster(*env_list)
                
                # Check if it's an error response
                if isinstance(comparisons, dict) and 'error' in comparisons:
                    clusters_info = client.get_clusters_info()
                    all_contexts = clusters_info.get('contexts', [])
                    return f"{comparisons['error']}. Available contexts/clusters: {', '.join(all_contexts) if all_contexts else 'None found'}"
            except Exception as e:
                logger.error(f"Error in multi-cluster comparison: {e}")
                all_available = client.get_available_environments()
                return f"Error comparing environments: {str(e)}. Available environments: {', '.join(sorted(all_available)) if all_available else 'None found'}"
        
        mismatched = [c for c in comparisons if c.get('is_mismatched', False)]
        
        # Format for table display with improved headers
        table_data = []
        for comp in comparisons:
            service_name = comp.get('service_name', 'unknown')
            versions = comp.get('versions', {})
            row = {'Service Name': service_name}
            for env in env_list:
                version = versions.get(env)
                # Use descriptive header: "{env} Version"
                header = f'{env.capitalize()} Version'
                if version:
                    row[header] = version
                else:
                    row[header] = 'Not Present'
            table_data.append(row)
        
        result = {
            'environments_compared': env_list,
            'total_services': len(comparisons),
            'mismatched_services': len(mismatched),
            'table_data': table_data,  # Formatted for table display
            'comparisons': comparisons,  # Keep original for detailed info
            'mismatched': mismatched,
            'multi_cluster': False
        }
        
        return str(result)
    except Exception as e:
        logger.error(f"Error in compare_versions tool: {e}")
        return f"Error comparing versions: {str(e)}"


@tool
def get_configmaps_missing_telemetry(environment: Optional[str] = None) -> str:
    """Get ConfigMaps that are missing telemetry flags.
    
    Args:
        environment: Filter by environment name (any environment name)
    
    Returns:
        JSON string with ConfigMaps missing telemetry. If environment doesn't exist, includes warning and available environments.
    """
    try:
        client = initialize_k8s_client()
        
        if environment:
            # Validate environment exists
            exists, available = client.validate_environment(environment)
            configmaps = client.get_configmaps_missing_telemetry(environment=environment)
            
            if not exists and len(configmaps) == 0:
                return f"ENVIRONMENT_NOT_FOUND: Environment '{environment}' does not exist. Available environments: {', '.join(available) if available else 'None found'}"
        else:
            configmaps = client.get_configmaps_missing_telemetry(environment=environment)
        
        result = [{
            'name': cm.name,
            'namespace': cm.namespace,
            'environment': cm.environment
        } for cm in configmaps]
        
        return str(result)
    except Exception as e:
        logger.error(f"Error in get_configmaps_missing_telemetry tool: {e}")
        return f"Error fetching configmaps: {str(e)}"


@tool
def list_available_environments() -> str:
    """List all available environments found in the Kubernetes cluster.
    
    Returns:
        JSON string with list of available environment names
    """
    try:
        client = initialize_k8s_client()
        environments = client.get_available_environments()
        
        result = {
            'available_environments': environments,
            'count': len(environments)
        }
        
        if not environments:
            return "No environments found in the cluster. Environments are detected from pod and configmap namespaces/labels."
        
        return str(result)
    except Exception as e:
        logger.error(f"Error in list_available_environments tool: {e}")
        return f"Error listing environments: {str(e)}"


@tool
def get_environment_summary(environment: str) -> str:
    """Get summary of an environment including pod counts and status.
    
    Args:
        environment: Environment name (any environment name)
    
    Returns:
        JSON string with environment summary. If environment doesn't exist, includes warning and available environments.
    """
    try:
        client = initialize_k8s_client()
        
        # Validate environment exists
        exists, available = client.validate_environment(environment)
        
        pods = client.get_pods_by_environment(environment)
        configmaps = client.get_configmaps_by_environment(environment)
        
        if not exists and len(pods) == 0 and len(configmaps) == 0:
            return f"ENVIRONMENT_NOT_FOUND: Environment '{environment}' does not exist. Available environments: {', '.join(available) if available else 'None found'}"
        
        running_pods = [p for p in pods if p.status == 'Running']
        failed_pods = [p for p in pods if p.status not in ['Running', 'Succeeded']]
        
        services = list(set([p.labels.get('app') or p.labels.get('app.kubernetes.io/name') 
                           for p in pods if p.labels]))
        
        result = {
            'environment': environment,
            'total_pods': len(pods),
            'running_pods': len(running_pods),
            'failed_pods': len(failed_pods),
            'configmaps_count': len(configmaps),
            'services': services,
            'exists': exists,
            'available_environments': available if not exists else None
        }
        
        return str(result)
    except Exception as e:
        logger.error(f"Error in get_environment_summary tool: {e}")
        return f"Error fetching environment summary: {str(e)}"


# List of all available tools
@tool
def find_environment_cluster(environment: str) -> str:
    """Find which cluster/context contains a specific environment.
    
    Args:
        environment: Environment name to search for
    
    Returns:
        JSON string with cluster/context information where the environment was found
    """
    try:
        client = initialize_k8s_client()
        env_info = client.find_environment_in_clusters(environment)
        
        if env_info.get('found'):
            contexts = env_info.get('contexts', [])
            result = {
                'environment': environment,
                'found': True,
                'clusters': contexts,
                'message': f"Environment '{environment}' found in cluster(s): {', '.join(contexts)}"
            }
        else:
            all_contexts = env_info.get('all_contexts', [])
            result = {
                'environment': environment,
                'found': False,
                'clusters': [],
                'all_available_clusters': all_contexts,
                'message': f"Environment '{environment}' not found in any cluster. Available clusters: {', '.join(all_contexts) if all_contexts else 'None'}"
            }
        
        return str(result)
    except Exception as e:
        logger.error(f"Error in find_environment_cluster tool: {e}")
        return f"Error finding environment cluster: {str(e)}"


@tool
def list_clusters() -> str:
    """List all available Kubernetes clusters/contexts from kubeconfig.
    
    Returns:
        JSON string with cluster information including count and list of clusters/contexts
    """
    try:
        client = initialize_k8s_client()
        clusters_info = client.get_clusters_info()
        
        result = {
            'cluster_count': clusters_info.get('count', 0),
            'clusters': clusters_info.get('clusters', []),
            'contexts': clusters_info.get('contexts', []),
            'current_context': clusters_info.get('current_context'),
            'type': clusters_info.get('type', 'unknown')
        }
        
        if clusters_info.get('error'):
            return f"Error getting cluster information: {clusters_info['error']}"
        
        return str(result)
    except Exception as e:
        logger.error(f"Error in list_clusters tool: {e}")
        return f"Error listing clusters: {str(e)}"


AGENT_TOOLS = [
    get_pods,
    get_configmaps,
    compare_versions,
    get_configmaps_missing_telemetry,
    get_environment_summary,
    list_available_environments,
    list_clusters,
    find_environment_cluster
]

