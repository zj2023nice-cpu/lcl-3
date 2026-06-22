import { get } from './request'

export const getStats = () => get('/api/dashboard/stats')

export const getConsumption = () => get('/api/dashboard/consumption')

export const getTopRecipes = () => get('/api/dashboard/top-recipes')

export const getStalledBatches = () => get('/api/dashboard/stalled-batches')
