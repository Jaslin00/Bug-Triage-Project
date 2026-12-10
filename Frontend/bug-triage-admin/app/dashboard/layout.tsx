"use client"

import { useEffect, useState, type ReactNode } from "react"
import { usePathname, useRouter } from "next/navigation"
import { Sidebar } from "@/components/sidebar"
import { authService } from "@/lib/api/services/auth.service"

export default function DashboardLayout({ children }: { children: ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const [approvedPath, setApprovedPath] = useState<string | null>(null)
  const [error, setError] = useState(false)
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    let active = true
    const token = authService.getToken()
    setApprovedPath(null)
    setError(false)

    async function verify() {
      if (!token) {
        router.replace("/")
        return
      }
      const result = await authService.verifySession()
      if (!active || token !== authService.getToken()) return
      if (result.data?.role === "admin") {
        setApprovedPath(pathname)
      } else if (result.error && [400, 401, 403].includes(result.error.code)) {
        authService.logout()
        router.replace("/")
      } else {
        setError(true)
      }
    }

    function onStorage(event: StorageEvent) {
      if (event.key === "access_token" || event.key === null) {
        setApprovedPath(null)
        setRevision(value => value + 1)
      }
    }
    window.addEventListener("storage", onStorage)
    void verify()
    return () => {
      active = false
      window.removeEventListener("storage", onStorage)
    }
  }, [pathname, revision, router])

  if (approvedPath !== pathname) {
    if (error) return <div role="alert">Could not verify your session. <button onClick={() => setRevision(value => value + 1)}>Try again</button></div>
    return <p role="status">Checking administrator access…</p>
  }
  return (
    <div className="flex h-screen bg-[#0f172a]">
      <Sidebar />
      <div className="flex-1 overflow-auto">{children}</div>
    </div>
  )
}
