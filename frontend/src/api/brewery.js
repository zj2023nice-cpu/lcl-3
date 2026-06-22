import { get, post, put } from './request'

export const getBreweries = () => get('/api/breweries/')

export const getBrewery = (id) => get(`/api/breweries/${id}`)

export const createBrewery = (data) => post('/api/breweries/', data)

export const updateBrewery = (id, data) => put(`/api/breweries/${id}`, data)
