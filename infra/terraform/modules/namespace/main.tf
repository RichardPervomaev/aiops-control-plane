resource "kubernetes_namespace" "ml_platform" {
  metadata {
    name = "ml-platform"
  }
}
