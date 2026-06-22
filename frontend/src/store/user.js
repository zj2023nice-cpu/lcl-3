import { defineStore } from 'pinia'
import { login as loginApi, getMe } from '@/api/auth'
import router from '@/router'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    role: localStorage.getItem('role') || '',
  }),

  getters: {
    isLoggedIn: (state) => !!state.token,
    userRole: (state) => state.role,
  },

  actions: {
    setToken(token) {
      this.token = token
      localStorage.setItem('token', token)
    },

    async login(credentials) {
      const res = await loginApi(credentials)
      this.setToken(res.access_token)
      await this.fetchMe()
      return res
    },

    logout() {
      this.token = ''
      this.user = null
      this.role = ''
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      localStorage.removeItem('role')
      router.push('/login')
    },

    async fetchMe() {
      try {
        const res = await getMe()
        this.user = res
        this.role = res.role
        localStorage.setItem('user', JSON.stringify(res))
        localStorage.setItem('role', res.role)
      } catch {
        this.logout()
      }
    },
  },
})
