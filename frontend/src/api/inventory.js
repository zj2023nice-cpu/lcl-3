import { get, post, put } from './request'

export const getItems = (params) => get('/api/inventory/', params)

export const getItem = (id) => get(`/api/inventory/${id}`)

export const createItem = (data) => post('/api/inventory/', data)

export const updateItem = (id, data) => put(`/api/inventory/${id}`, data)

export const getStockAlerts = () => get('/api/inventory/alerts')
