<template>
  <div class="test-page">
    <h1 class="test-title">🍺 发酵曲线图 - 预测功能测试</h1>

    <div class="test-controls">
      <el-button type="primary" @click="loadNormalData">正常发酵数据</el-button>
      <el-button type="warning" @click="loadSameDateData">相同日期数据</el-button>
      <el-button type="success" @click="loadFewData">少量数据</el-button>
      <el-button type="info" @click="loadStalledData">发酵停滞数据</el-button>
    </div>

    <div class="chart-wrapper">
      <FermentationChart :data-points="dataPoints" />
    </div>

    <div class="debug-info">
      <h3>调试信息</h3>
      <p><strong>数据点数量:</strong> {{ dataPoints.length }}</p>
      <p><strong>数据点:</strong></p>
      <ul>
        <li v-for="(p, i) in dataPoints" :key="i">
          {{ p.date }} - {{ p.gravity.toFixed(3) }} SG
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import dayjs from 'dayjs'
import FermentationChart from '@/components/batch/FermentationChart.vue'

const dataPoints = ref([])

const loadNormalData = () => {
  const today = dayjs()
  const points = []
  const startGravity = 1.060
  
  for (let i = 0; i < 7; i++) {
    const date = today.subtract(6 - i, 'day')
    const gravity = startGravity - (i * 0.006) + (Math.random() - 0.5) * 0.002
    points.push({
      date: date.format('YYYY-MM-DD HH:mm:ss'),
      gravity: Math.max(1.005, gravity),
    })
  }
  
  dataPoints.value = points
}

const loadSameDateData = () => {
  const today = dayjs()
  const points = []
  
  for (let i = 0; i < 5; i++) {
    points.push({
      date: today.format('YYYY-MM-DD HH:mm:ss'),
      gravity: 1.050 + i * 0.001,
    })
  }
  
  dataPoints.value = points
}

const loadFewData = () => {
  const today = dayjs()
  dataPoints.value = [
    { date: today.subtract(1, 'day').format('YYYY-MM-DD HH:mm:ss'), gravity: 1.055 },
    { date: today.format('YYYY-MM-DD HH:mm:ss'), gravity: 1.048 },
  ]
}

const loadStalledData = () => {
  const today = dayjs()
  const points = []
  
  for (let i = 0; i < 5; i++) {
    const date = today.subtract(4 - i, 'day')
    const gravity = i < 2 ? 1.060 - i * 0.010 : 1.040
    points.push({
      date: date.format('YYYY-MM-DD HH:mm:ss'),
      gravity: gravity,
    })
  }
  
  dataPoints.value = points
}

loadNormalData()
</script>

<style scoped>
.test-page {
  padding: 24px;
  max-width: 900px;
  margin: 0 auto;
}

.test-title {
  color: #5d3a1a;
  margin-bottom: 20px;
  font-size: 24px;
}

.test-controls {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.chart-wrapper {
  background: #faf6f0;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 20px;
}

.debug-info {
  background: #f5f5f5;
  border-radius: 8px;
  padding: 16px;
  font-size: 13px;
  color: #666;
}

.debug-info h3 {
  margin: 0 0 10px 0;
  color: #333;
}

.debug-info ul {
  margin: 8px 0 0 0;
  padding-left: 20px;
}

.debug-info li {
  margin-bottom: 4px;
  font-family: monospace;
}
</style>
