import axios from 'axios'
import { z } from 'zod'

const ApiErrorSchema = z.object({ error: z.string() })

export const http = axios.create({
  baseURL: '/api',
  timeout: 65_000,
  headers: { Accept: 'application/json' },
})

export function apiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const parsed = ApiErrorSchema.safeParse(error.response?.data)
    if (parsed.success) return parsed.data.error
    if (error.code === 'ECONNABORTED') {
      return 'The diagnostic request took too long. Try again.'
    }
    if (!error.response) {
      return 'The local diagnostics service is unavailable. Start Neqstron and try again.'
    }
    return `The local service returned an unexpected response (${error.response.status}).`
  }
  if (error instanceof z.ZodError) {
    return 'The local service returned data in an unexpected format.'
  }
  if (error instanceof Error) return error.message
  return 'Something unexpected happened. Try again.'
}
