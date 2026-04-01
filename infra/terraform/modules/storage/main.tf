resource "kubernetes_persistent_volume_claim" "aiops_api" {
  metadata {
    name      = "aiops-api-storage"
    namespace = "ml-platform"
  }
  spec {
    access_modes = ["ReadWriteOnce"]
    resources {
      requests = {
        storage = "2Gi"
      }
    }
  }
}
