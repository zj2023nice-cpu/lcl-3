import { get } from './request'

export const getStats = () => get('/api/dashboard/stats')

export const getConsumption = () => get('/api/dashboard/consumption')

export const getTopRecipes = () => get('/api/dashboard/top-recipes')

export const getStalledBatches = () => get('/api/dashboard/stalled-batches')

export const getTastingTrend = (params) => get('/api/dashboard/tasting-trend', params)

export const getTastingAnomalies = (params) => get('/api/dashboard/tasting-anomalies', params)

export const getTastingCorrelation = (params) => get('/api/dashboard/tasting-correlation', params)
