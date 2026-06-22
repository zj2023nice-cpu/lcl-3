import { get, post, put } from './request'

export const getTastingNotes = (params) => get('/api/tasting/', params)

export const createTastingNote = (data) => post('/api/tasting/', data)

export const getBatchTastingNotes = (batchId) => get(`/api/tasting/batch/${batchId}`)

export const updateTastingNote = (id, data) => put(`/api/tasting/${id}`, data)

export const getTastingRadar = (batchId) => get(`/api/tasting/batch/${batchId}/radar`)
