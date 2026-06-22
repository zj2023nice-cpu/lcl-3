import { get, post, put, del } from './request'

export const getBatches = (params) => get('/api/batches/', params)

export const getBatch = (id) => get(`/api/batches/${id}`)

export const createBatch = (data) => post('/api/batches/', data)

export const updateBatch = (id, data) => put(`/api/batches/${id}`, data)

export const copyBatch = (id) => post(`/api/batches/${id}/copy`)

export const addBrewLog = (id, data) => post(`/api/batches/${id}/logs`, data)

export const getFermentationCurve = (id) => get(`/api/batches/${id}/fermentation-curve`)

export const getBatchMetrics = (id) => get(`/api/batches/${id}/metrics`)

export const checkStalled = (id) => get(`/api/batches/${id}/stalled-check`)

export const uploadPhotos = (batchId, formData, config) =>
  post(`/api/batches/${batchId}/photos`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    ...config,
  })

export const getBatchPhotos = (batchId, params) =>
  get(`/api/batches/${batchId}/photos`, params)

export const getPhoto = (batchId, photoId) =>
  get(`/api/batches/${batchId}/photos/${photoId}`)

export const deletePhoto = (batchId, photoId) =>
  del(`/api/batches/${batchId}/photos/${photoId}`)

export const deletePhotosBulk = (batchId, photoIds) =>
  del(`/api/batches/${batchId}/photos`, { params: { photo_ids: photoIds } })

export const runOcrOnPhotos = (batchId, photoIds) =>
  post(`/api/batches/${batchId}/photos/ocr`, { photo_ids: photoIds })

export const runOcrSinglePhoto = (batchId, photoId) =>
  post(`/api/batches/${batchId}/photos/${photoId}/ocr`)

export const correctGravityReading = (batchId, photoId, data) =>
  put(`/api/batches/${batchId}/photos/${photoId}/reading`, data)
