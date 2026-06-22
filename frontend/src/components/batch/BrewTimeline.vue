<template>
  <div class="brew-timeline">
    <div class="timeline-scroll">
      <div class="timeline-track">
        <div
          v-for="(stage, index) in stages"
          :key="stage.key"
          class="stage-wrapper"
          @click="toggleExpand(stage.key)"
        >
          <div class="stage-node" :class="getNodeClass(stage.key)">
            <div class="node-icon">
              <el-icon v-if="isCompleted(stage.key)" :size="18"><CircleCheck /></el-icon>
              <span v-else class="stage-emoji">{{ stage.icon }}</span>
            </div>
            <div v-if="isActive(stage.key)" class="pulse-ring" />
          </div>
          <div class="stage-label">{{ stage.name }}</div>
          <div v-if="getLogForStage(stage.key)?.timestamp" class="stage-time">
            {{ formatTime(getLogForStage(stage.key).timestamp) }}
          </div>
          <div v-else class="stage-time stage-time-pending">未记录</div>

          <div
            v-if="index < stages.length - 1"
            class="connector"
            :class="{ 'connector-done': isCompleted(stage.key) }"
          />

          <transition name="slide">
            <div v-if="expandedStage === stage.key" class="stage-detail" @click.stop>
              <div v-if="getLogForStage(stage.key)" class="detail-content">
                <div class="detail-grid">
                  <div v-if="getLogForStage(stage.key)?.temperature != null" class="detail-item">
                    <span class="detail-label">温度</span>
                    <span class="detail-value">{{ getLogForStage(stage.key).temperature }} °C</span>
                  </div>
                  <div v-if="getLogForStage(stage.key)?.gravity != null" class="detail-item">
                    <span class="detail-label">比重</span>
                    <span class="detail-value">{{ getLogForStage(stage.key).gravity.toFixed(3) }}</span>
                  </div>
                  <div v-if="getLogForStage(stage.key)?.ph != null" class="detail-item">
                    <span class="detail-label">pH</span>
                    <span class="detail-value">{{ getLogForStage(stage.key).ph }}</span>
                  </div>
                </div>
                <div v-if="getLogForStage(stage.key)?.notes" class="detail-notes">
                  <div class="detail-label">备注</div>
                  <div class="detail-notes-text">{{ getLogForStage(stage.key).notes }}</div>
                </div>
                <div
                  v-if="(getLogForStage(stage.key)?.photos && getLogForStage(stage.key).photos.length > 0) || getLogForStage(stage.key)?.photo_url"
                  class="detail-photos"
                >
                  <div class="detail-label">照片 ({{ getPhotoCount(stage.key) }})</div>
                  <div class="photo-grid-small">
                    <el-image
                      v-if="getLogForStage(stage.key)?.photo_url"
                      :src="getLogForStage(stage.key).photo_url"
                      :preview-src-list="buildPreviewList(stage.key)"
                      :initial-index="0"
                      fit="cover"
                      class="photo-thumb-small"
                      preview-teleported
                    />
                    <el-image
                      v-for="(p, idx) in getLogForStage(stage.key)?.photos || []"
                      :key="p.id || idx"
                      :src="p.thumbnail_path || p.file_path"
                      :preview-src-list="buildPreviewList(stage.key)"
                      :initial-index="getLogForStage(stage.key)?.photo_url ? idx + 1 : idx"
                      fit="cover"
                      class="photo-thumb-small"
                      preview-teleported
                    >
                      <template #error>
                        <div class="image-error">加载失败</div>
                      </template>
                    </el-image>
                  </div>
                </div>
              </div>
              <el-empty v-else description="暂无记录" :image-size="50" />
            </div>
          </transition>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import dayjs from 'dayjs'

const props = defineProps({
  logs: {
    type: Array,
    default: () => [],
  },
  currentStage: {
    type: String,
    default: '',
  },
})

const emit = defineEmits([])

const expandedStage = ref(null)

const stages = [
  { key: 'mash', name: '糖化', icon: '🌾' },
  { key: 'sparge', name: '过滤', icon: '💧' },
  { key: 'boil', name: '煮沸', icon: '🔥' },
  { key: 'whirlpool', name: '漩沉', icon: '🌀' },
  { key: 'chill', name: '冷却', icon: '❄️' },
  { key: 'pitch', name: '接种', icon: '🦠' },
  { key: 'primary', name: '主发酵', icon: '🍺' },
  { key: 'dry_hop', name: '干投', icon: '🌿' },
  { key: 'cold_crash', name: '冷沉', icon: '🧊' },
  { key: 'package', name: '包装', icon: '📦' },
]

const stageOrder = stages.map(s => s.key)

const getLogForStage = (stageKey) => {
  const logs = props.logs || []
  const matched = logs.filter(l => l.stage === stageKey)
  if (matched.length === 0) return null
  return matched[matched.length - 1]
}

const isCompleted = (stageKey) => {
  const idx = stageOrder.indexOf(stageKey)
  const currentIdx = stageOrder.indexOf(props.currentStage)
  if (currentIdx === -1) return !!getLogForStage(stageKey)
  return idx < currentIdx || (idx === currentIdx && !!getLogForStage(stageKey)?.timestamp)
}

const isActive = (stageKey) => {
  return props.currentStage === stageKey && !getLogForStage(stageKey)?.timestamp
}

const getNodeClass = (stageKey) => {
  if (isCompleted(stageKey)) return 'node-completed'
  if (isActive(stageKey)) return 'node-active'
  return 'node-pending'
}

const toggleExpand = (stageKey) => {
  expandedStage.value = expandedStage.value === stageKey ? null : stageKey
}

const formatTime = (val) => val ? dayjs(val).format('MM-DD HH:mm') : '—'

const getPhotoCount = (stageKey) => {
  const log = getLogForStage(stageKey)
  if (!log) return 0
  let count = log.photos ? log.photos.length : 0
  if (log.photo_url) count += 1
  return count
}

const buildPreviewList = (stageKey) => {
  const log = getLogForStage(stageKey)
  if (!log) return []
  const list = []
  if (log.photo_url) list.push(log.photo_url)
  if (log.photos) {
    for (const p of log.photos) {
      list.push(p.file_path)
    }
  }
  return list
}
</script>

<style scoped>
.brew-timeline {
  width: 100%;
}

.timeline-scroll {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  padding-bottom: 12px;
}

.timeline-track {
  display: flex;
  gap: 8px;
  min-width: max-content;
  padding: 8px 4px;
  position: relative;
}

.stage-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  position: relative;
  cursor: pointer;
  padding: 8px 4px;
  min-width: 72px;
}

.stage-node {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  z-index: 2;
  border: 2px solid;
  background: #fff;
  transition: all 0.3s ease;
  min-height: 44px;
}

.node-completed {
  border-color: #67c23a;
  background: #67c23a;
  color: #fff;
}

.node-active {
  border-color: #e6a23c;
  background: #fff7e6;
  color: #e6a23c;
}

.node-pending {
  border-color: #d4b48a;
  background: #faf3e7;
  color: #a67c52;
}

.node-icon {
  display: flex;
  align-items: center;
  justify-content: center;
}

.stage-emoji {
  font-size: 18px;
}

.node-completed .node-icon {
  color: #fff;
}

.pulse-ring {
  position: absolute;
  top: -4px;
  left: -4px;
  right: -4px;
  bottom: -4px;
  border-radius: 50%;
  border: 2px solid #e6a23c;
  animation: pulse 1.5s ease-out infinite;
  z-index: -1;
}

@keyframes pulse {
  0% {
    transform: scale(0.9);
    opacity: 0.8;
  }
  100% {
    transform: scale(1.4);
    opacity: 0;
  }
}

.stage-label {
  margin-top: 8px;
  font-size: 13px;
  font-weight: 600;
  color: #5d3a1a;
  white-space: nowrap;
}

.stage-time {
  margin-top: 4px;
  font-size: 11px;
  color: #7a4f2e;
  font-family: monospace;
}

.stage-time-pending {
  color: #c49a6c;
}

.connector {
  position: absolute;
  top: 30px;
  left: calc(50% + 22px);
  width: calc(100% - 36px);
  height: 2px;
  background: #e5cba8;
  z-index: 1;
}

.connector-done {
  background: linear-gradient(90deg, #67c23a, #a67c52);
}

.stage-detail {
  margin-top: 12px;
  background: #fff;
  border-radius: 8px;
  padding: 12px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.12);
  width: 240px;
  position: absolute;
  top: 100px;
  z-index: 10;
}

.detail-content {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.detail-item {
  background: #f7efe2;
  border-radius: 6px;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.detail-label {
  font-size: 11px;
  color: #a67c52;
  font-weight: 500;
}

.detail-value {
  font-size: 15px;
  font-weight: 700;
  color: #5d3a1a;
}

.detail-notes {
  background: #faf3e7;
  border-radius: 6px;
  padding: 8px 10px;
}

.detail-notes-text {
  font-size: 13px;
  color: #5d3a1a;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-all;
}

.detail-photos {
  background: #faf3e7;
  border-radius: 6px;
  padding: 8px 10px;
}

.photo-grid-small {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 6px;
  margin-top: 6px;
}

.photo-thumb-small {
  width: 100%;
  height: 64px;
  border-radius: 4px;
  cursor: zoom-in;
  background: #f0e6d6;
}

.image-error {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  color: #c49a6c;
  background: #f0e6d6;
  border-radius: 4px;
}

.slide-enter-active,
.slide-leave-active {
  transition: all 0.25s ease;
}

.slide-enter-from,
.slide-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}
</style>
