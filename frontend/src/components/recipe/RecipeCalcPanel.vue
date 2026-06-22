<template>
  <div class="calc-panel">
    <div class="calc-card" :style="{ borderTopColor: ogColor }">
      <div class="calc-label">原麦汁浓度 (OG)</div>
      <div class="calc-value" :style="{ color: ogColor }">{{ formatOg(calc.og) }}</div>
      <div class="calc-unit">SG</div>
    </div>
    <div class="calc-card" :style="{ borderTopColor: fgColor }">
      <div class="calc-label">终了浓度 (FG)</div>
      <div class="calc-value" :style="{ color: fgColor }">{{ formatOg(calc.fg) }}</div>
      <div class="calc-unit">SG</div>
    </div>
    <div class="calc-card" :style="{ borderTopColor: abvColor }">
      <div class="calc-label">酒精度 (ABV)</div>
      <div class="calc-value" :style="{ color: abvColor }">{{ formatPercent(calc.abv) }}</div>
      <div class="calc-unit">%</div>
    </div>
    <div class="calc-card" :style="{ borderTopColor: ibuColor }">
      <div class="calc-label">苦味值 (IBU)</div>
      <div class="calc-value" :style="{ color: ibuColor }">{{ calc.ibu?.toFixed(1) || '0.0' }}</div>
      <div class="ibu-bar">
        <div class="ibu-fill" :style="{ width: ibuPercent + '%', background: ibuColor }" />
      </div>
    </div>
    <div class="calc-card" :style="{ borderTopColor: srmHex }">
      <div class="calc-label">色度 (SRM)</div>
      <div class="calc-value">{{ calc.srm?.toFixed(1) || '0.0' }}</div>
      <div class="srm-swatch" :style="{ background: srmHex }" />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  calculation: {
    type: Object,
    default: () => ({ og: 1, fg: 1, abv: 0, ibu: 0, srm: 0 }),
  },
})

const calc = computed(() => props.calculation || { og: 1, fg: 1, abv: 0, ibu: 0, srm: 0 })

const ogColor = '#8b5e3c'
const fgColor = '#a67c52'

const abvColor = computed(() => {
  const abv = calc.value.abv || 0
  if (abv < 5) return '#67c23a'
  if (abv <= 8) return '#e6a23c'
  return '#f56c6c'
})

const ibuColor = computed(() => {
  const ibu = calc.value.ibu || 0
  if (ibu < 20) return '#67c23a'
  if (ibu <= 50) return '#e6a23c'
  return '#f56c6c'
})

const ibuPercent = computed(() => Math.min((calc.value.ibu || 0) / 100 * 100, 100))

const srmHex = computed(() => {
  const srm = calc.value.srm || 0
  const r = Math.max(0, Math.min(255, Math.round(255 - srm * 12)))
  const g = Math.max(0, Math.min(255, Math.round(200 - srm * 18)))
  const b = Math.max(0, Math.min(255, Math.round(100 - srm * 15)))
  return `rgb(${r}, ${g}, ${b})`
})

const formatOg = (val) => val ? val.toFixed(3) : '1.000'
const formatPercent = (val) => val ? val.toFixed(1) : '0.0'
</script>

<style scoped>
.calc-panel {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 16px;
}

.calc-card {
  background: #fff;
  border-radius: 12px;
  padding: 16px;
  border-top: 3px solid #d4b48a;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
  transition: transform 0.2s, box-shadow 0.2s;
}

.calc-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(93, 58, 26, 0.14);
}

.calc-label {
  font-size: 12px;
  color: #a67c52;
  margin-bottom: 8px;
  font-weight: 500;
}

.calc-value {
  font-size: 24px;
  font-weight: 700;
  color: #5d3a1a;
  margin-bottom: 4px;
}

.calc-unit {
  font-size: 12px;
  color: #c49a6c;
}

.ibu-bar {
  height: 6px;
  background: #f0dfc8;
  border-radius: 3px;
  margin-top: 8px;
  overflow: hidden;
}

.ibu-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.4s ease;
}

.srm-swatch {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  margin-top: 6px;
  border: 2px solid #e5cba8;
  box-shadow: inset 0 1px 3px rgba(0, 0, 0, 0.2);
}
</style>
