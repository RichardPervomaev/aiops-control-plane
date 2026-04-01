module "namespace" {
  source         = "../../modules/namespace"
  namespace_name = var.namespace
}

module "storage" {
  source         = "../../modules/storage"
  namespace_name = var.namespace
}

module "platform_release" {
  source         = "../../modules/helm_release"
  namespace_name = var.namespace
  release_name   = var.release_name
  chart_path     = "../../../../helm/aiops-platform"
}
