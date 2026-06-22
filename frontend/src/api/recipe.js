import { get, post, put, del } from './request'

export const getRecipes = (params) => get('/api/recipes/', params)

export const searchRecipesAdvanced = (data) => post('/api/recipes/search', data)

export const getRecipeMetaStyles = () => get('/api/recipes/meta/styles')

export const getRecipeMetaTags = () => get('/api/recipes/meta/tags')

export const getRecipeViews = () => get('/api/recipes/views')

export const createRecipeView = (data) => post('/api/recipes/views', data)

export const updateRecipeView = (id, data) => put(`/api/recipes/views/${id}`, data)

export const deleteRecipeView = (id) => del(`/api/recipes/views/${id}`)

export const getRecipe = (id) => get(`/api/recipes/${id}`)

export const createRecipe = (data) => post('/api/recipes/', data)

export const updateRecipe = (id, data) => put(`/api/recipes/${id}`, data)

export const deleteRecipe = (id) => del(`/api/recipes/${id}`)

export const createVersion = (id, data) => post(`/api/recipes/${id}/versions`, data)

export const getVersions = (id) => get(`/api/recipes/${id}/versions`)

export const getVersion = (id, vid) => get(`/api/recipes/${id}/versions/${vid}`)

export const calculateRecipe = (id, params) => get(`/api/recipes/${id}/calculate`, params)

export const compareVersions = (id, vid1, vid2) => get(`/api/recipes/${id}/compare`, { version1: vid1, version2: vid2 })
