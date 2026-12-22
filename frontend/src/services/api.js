import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

function getErrorMessage(error) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      return detail.map(item => item.msg).filter(Boolean).join(' ')
    }
    if (typeof error.message === 'string') return error.message
  }
  return 'The API request failed.'
}

export async function connectToDatabase(credentials) {
  try {
    const response = await api.post('/connect', credentials)
    return response.data
  } catch (error) {
    throw new Error(getErrorMessage(error), { cause: error })
  }
}

export async function analyzeTable(table, connection, dependencies = []) {
  try {
    const response = await api.post(`/analyze/${encodeURIComponent(table)}`, {
      connection,
      dependencies,
    })
    return response.data
  } catch (error) {
    throw new Error(getErrorMessage(error), { cause: error })
  }
}
