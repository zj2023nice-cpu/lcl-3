import { get, post, put } from './request'

export const login = (data) => post('/api/auth/login', data)

export const refreshToken = (data) => post('/api/auth/refresh', data)

export const changePassword = (data) => post('/api/auth/change-password', data)

export const getMe = () => get('/api/auth/me')

export const getUsers = (params) => get('/api/users/', params)

export const createUser = (data) => post('/api/users/', data)

export const updateUser = (id, data) => put(`/api/users/${id}`, data)
