import { API_BASE_URL } from "./api"
import { getToken } from "./auth"

const WS_BASE_URL = API_BASE_URL.replace(/^http/, "ws")

export function createNotificationsWS(onChange: () => void) {
    let socket: WebSocket | undefined
    let timer: ReturnType<typeof setTimeout> | undefined
    let stopped = false

    function connect() {
        const token = getToken()
        if (stopped || !token) return
        const ws = new WebSocket(`${WS_BASE_URL}/ws/notifications`)
        socket = ws
        ws.onopen = () => ws.send(token)
        ws.onmessage = onChange
        ws.onclose = (event) => {
            if (!stopped && event.code !== 1008) timer = setTimeout(connect, 3000)
        }
    }

    connect()
    return { disconnect() {
        stopped = true
        clearTimeout(timer)
        socket?.close()
    } }
}
