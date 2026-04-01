provider "helm" {
  kubernetes {
    config_path = "~/.kube/config"
  }
}

resource "helm_release" "aiops_platform" {
  name      = "aiops-platform"
  chart     = "/home/mluser/ml-platform/helm/aiops-platform"
  namespace = "ml-platform"
  values    = ["/home/mluser/ml-platform/helm/aiops-platform/values-local.yaml"]
}
