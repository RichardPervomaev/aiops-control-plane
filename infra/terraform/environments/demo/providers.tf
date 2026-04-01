provider "kubernetes" {
  config_path    = "~/.kube/config"
  config_context = "kind-ml-platform"
}

provider "helm" {
  kubernetes {
    config_path    = "~/.kube/config"
    config_context = "kind-ml-platform"
  }
}
