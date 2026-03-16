<template>
  <div class="admin-list">
    <div class="page-header">
      <div class="page-title">
        <h1>管理员列表</h1>
        <p class="subtitle">查看后台管理员账号</p>
      </div>
      <div class="page-actions">
        <el-button @click="fetchList">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <el-card class="table-card" shadow="never">
      <el-empty
        v-if="!loading && admins.length === 0"
        description="暂无管理员"
        class="table-empty"
      />
      <el-table
        v-else
        v-loading="loading"
        :data="admins"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="role" label="角色" min-width="120">
          <template #default="{ row }">
            <el-tag v-if="row.role === 'super_admin'" type="danger" size="small">超级管理员</el-tag>
            <el-tag v-else size="small">{{ row.role }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" min-width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { listAdmins, type AdminItem } from '@/api/admins'

const loading = ref(false)
const admins = ref<AdminItem[]>([])

function formatTime(iso: string) {
  if (!iso) return '-'
  try {
    const d = new Date(iso)
    return d.toLocaleString('zh-CN')
  } catch {
    return iso
  }
}

async function fetchList() {
  loading.value = true
  try {
    admins.value = await listAdmins()
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchList()
})
</script>

<style scoped>
.admin-list {
  padding: 0;
}
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}
.page-title h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}
.page-title .subtitle {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.table-card {
  margin-top: 16px;
}
.table-empty {
  padding: 40px 0;
}
</style>
