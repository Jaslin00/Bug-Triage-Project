"use client"

import { useState, useEffect, useCallback } from "react"
import { getNotifications, markNotificationRead } from "@/lib/notifications"
import { createNotificationsWS } from "@/lib/websocket"
import type { Notification } from "@/lib/types"

export function useNotifications() {
    const [notifications, setNotifications] = useState<Notification[]>([])
    const [isLoading, setIsLoading] = useState(true)

    // ── Initial fetch ──────────────────────────────────────────────────────────
    useEffect(() => {
        let cancelled = false
        let request = 0
        async function refresh() {
            const current = ++request
            try {
                const saved = await getNotifications()
                if (!cancelled && current === request) setNotifications(saved)
            } finally {
                if (!cancelled) setIsLoading(false)
            }
        }
        const reload = () => { void refresh().catch(() => {}) }
        reload()
        const { disconnect } = createNotificationsWS(reload)
        return () => {
            cancelled = true
            disconnect()
        }
    }, [])

    // ── Mark as read ──────────────────────────────────────────────────────────
    const markRead = useCallback(async (id: number) => {
        // Optimistic update
        setNotifications((prev) =>
            prev.map((n) => (n.id === id ? { ...n, read: true } : n))
        )
        try {
            await markNotificationRead(id)
        } catch {
            // Revert on failure
            setNotifications((prev) =>
                prev.map((n) => (n.id === id ? { ...n, read: false } : n))
            )
        }
    }, [])

    const unreadCount = notifications.filter((n) => !n.read).length

    return { notifications, isLoading, unreadCount, markRead }
}
