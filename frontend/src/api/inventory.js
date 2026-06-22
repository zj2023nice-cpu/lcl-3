import { get, post, put } from './request'

export const getItems = (params) => get('/api/inventory/', params)

export const getItem = (id) => get(`/api/inventory/${id}`)

export const createItem = (data) => post('/api/inventory/', data)

export const updateItem = (id, data) => put(`/api/inventory/${id}`, data)

export const getStockAlerts = () => get('/api/inventory/alerts')

export const stockIn = (itemId, data) => post(`/api/inventory/${itemId}/stock-in`, data)

export const stockOut = (itemId, data) => post(`/api/inventory/${itemId}/stock-out`, data)

export const inventoryCheck = (itemId, data) => post(`/api/inventory/${itemId}/check`, data)

export const adjustStock = (itemId, data) => post(`/api/inventory/${itemId}/adjust`, data)

export const getFifoCost = (itemId) => get(`/api/inventory/${itemId}/fifo-cost`)

export const getHistoryList = (params) => get('/api/inventory/history/list', params)

export const approveHistory = (historyId, data) => put(`/api/inventory/history/${historyId}/approve`, data)
