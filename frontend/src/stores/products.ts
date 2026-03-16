/**
 * Product store using Pinia
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Product, ProductCreate, ProductUpdate, ProductFilters, ProductStats } from '@/types/product'
import { productApi } from '@/api'

export const useProductsStore = defineStore('products', () => {
  // State
  const products = ref<Product[]>([])
  const totalProducts = ref(0)
  const stats = ref<ProductStats | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  // Computed
  const productById = computed(() => {
    return (id: string) => products.value.find(p => p.id === id)
  })

  const productsByType = computed(() => {
    return (type: string) => products.value.filter(p => p.type === type)
  })

  // Actions
  async function fetchProducts(
    filters?: ProductFilters,
    params?: { limit?: number; offset?: number }
  ) {
    loading.value = true
    error.value = null
    try {
      const response = await productApi.list(filters, params)
      products.value = response.data.items
      totalProducts.value = response.data.total
    } catch (err: any) {
      error.value = err.message || 'Failed to fetch products'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function fetchProduct(id: string) {
    loading.value = true
    error.value = null
    try {
      const response = await productApi.get(id)
      const product = response.data

      // Update or add to list
      const index = products.value.findIndex(p => p.id === id)
      if (index >= 0) {
        products.value[index] = product
      } else {
        products.value.push(product)
      }

      return product
    } catch (err: any) {
      error.value = err.message || 'Failed to fetch product'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function createProduct(data: ProductCreate) {
    loading.value = true
    error.value = null
    try {
      const response = await productApi.create(data)
      products.value.unshift(response.data)
      return response.data
    } catch (err: any) {
      error.value = err.message || 'Failed to create product'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function updateProduct(id: string, data: ProductUpdate) {
    loading.value = true
    error.value = null
    try {
      const response = await productApi.update(id, data)
      const product = response.data

      // Update in list
      const index = products.value.findIndex(p => p.id === id)
      if (index >= 0) {
        products.value[index] = product
      }

      return product
    } catch (err: any) {
      error.value = err.message || 'Failed to update product'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function deleteProduct(id: string) {
    loading.value = true
    error.value = null
    try {
      await productApi.delete(id)

      // Remove from list
      products.value = products.value.filter(p => p.id !== id)
    } catch (err: any) {
      error.value = err.message || 'Failed to delete product'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function fetchStats() {
    error.value = null
    try {
      const response = await productApi.getStats()
      const d = response.data
      stats.value = {
        total: d.total_products,
        active: d.active_products,
        by_type: {},
      }
    } catch (err: any) {
      // 统计失败不阻塞列表，仅静默
      error.value = err.message || 'Failed to fetch stats'
    }
  }

  return {
    // State
    products,
    totalProducts,
    stats,
    loading,
    error,

    // Computed
    productById,
    productsByType,

    // Actions
    fetchProducts,
    fetchProduct,
    createProduct,
    updateProduct,
    deleteProduct,
    fetchStats,
  }
})
