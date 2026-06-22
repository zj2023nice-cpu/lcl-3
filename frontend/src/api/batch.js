import { get, post, put } from './request'

export const getBatches = (params) => get('/api/batches/', params)

export const getBatch = (id) => get(`/api/batches/${id}`)

export const createBatch = (data) => post('/api/batches/', data)

export const updateBatch = (id, data) => put(`/api/batches/${id}`, data)

export const copyBatch = (id) => post(`/api/batches/${id}/copy`)

export const addBrewLog = (id, data) => post(`/api/batches/${id}/logs`, data)

export const getFermentationCurve = (id) => get(`/api/batches/${id}/fermentation-curve`)

export const getBatchMetrics = (id) => get(`/api/batches/${id}/metrics`)

export const checkStalled = (id) => get(`/api/batches/${id}/stalled-check`)
