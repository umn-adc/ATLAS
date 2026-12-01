import createClient from 'openapi-fetch'
import type { components, paths } from './schema'

// Typed client for the ATLAS backend. Paths, params, bodies and responses are all
// checked against src/api/schema.d.ts, which is generated from the backend's OpenAPI
// spec. Requests go to /api/*, which Vite proxies to the backend in dev.
export const api = createClient<paths>()

// Shorthand for backend schemas, e.g. Schema<'Strategy'>
export type Schema<Name extends keyof components['schemas']> =
    components['schemas'][Name]

// Thrown by unwrap() so React Query sees a failed request as an error
export class ApiError extends Error {
    status: number
    body: unknown

    constructor(status: number, body: unknown) {
        super(errorMessage(status, body))
        this.status = status
        this.body = body
    }
}

// HTTPExceptions return {detail: string}; 422 validation errors return {detail: [...]}
function errorMessage(status: number, body: unknown): string {
    if (body && typeof body === 'object' && 'detail' in body) {
        const { detail } = body
        if (typeof detail === 'string') return detail
        if (Array.isArray(detail)) {
            return detail.map((d: { msg?: string }) => d.msg).join('; ')
        }
    }
    return `Request failed (${status})`
}

// Turns an openapi-fetch result into data or a thrown ApiError, for use in queryFn:
//   queryFn: () => unwrap(api.GET('/api/strategies/'))
export async function unwrap<T>(
    request: Promise<{ data?: T; error?: unknown; response: Response }>
): Promise<T> {
    const { data, error, response } = await request
    if (error !== undefined || !response.ok) {
        throw new ApiError(response.status, error)
    }
    return data as T
}
