import axios from 'axios'
import { ElMessage } from 'element-plus'

const service = axios.create({
  baseURL: '',
  timeout: 15000,
})

service.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

service.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const { status } = error.response || {}
    if (status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      window.location.href = '/login'
      ElMessage.error('登录已过期，请重新登录')
    } else if (status === 403) {
      ElMessage.error('没有权限执行此操作')
    } else {
      const message = error.response?.data?.detail || error.response?.data?.message || '请求失败'
      ElMessage.error(message)
    }
    return Promise.reject(error)
  }
)

export const get = (url, params, config = {}) => service.get(url, { params, ...config })
export const post = (url, data, config = {}) => service.post(url, data, config)
export const put = (url, data, config = {}) => service.put(url, data, config)
export const del = (url, config = {}) => service.delete(url, config)

export default service
