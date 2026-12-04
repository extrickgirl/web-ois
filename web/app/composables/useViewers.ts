export function useViewers(eventId: () => number) {
  const viewers = ref<number | null>(null)
  const connected = ref(false)
  let stream: EventSource | null = null
  let hiddenTimer: ReturnType<typeof setTimeout> | null = null
  let heartbeatTimer: ReturnType<typeof setInterval> | null = null
  let clientId: string | null = null
  let activeEventId: number | null = null

  function leave() {
    if (clientId && activeEventId !== null) {
      const url = `/api/live/events/${activeEventId}/viewers/leave?client_id=${encodeURIComponent(clientId)}`
      navigator.sendBeacon(url)
    }
  }

  function disconnect() {
    if (heartbeatTimer) { clearInterval(heartbeatTimer); heartbeatTimer = null }
    leave()
    stream?.close()
    stream = null
    clientId = null
    activeEventId = null
    connected.value = false
    viewers.value = null
  }

  function connect() {
    if (stream || document.visibilityState === 'hidden') return
    const id = eventId()
    if (!Number.isInteger(id) || id < 1) return
    const token = crypto.randomUUID()
    clientId = token
    activeEventId = id
    const source = new EventSource(`/api/live/events/${id}/viewers?client_id=${encodeURIComponent(token)}`)
    stream = source
    source.addEventListener('open', () => { connected.value = true })
    source.addEventListener('error', () => { connected.value = false })
    source.addEventListener('viewers', (message) => {
      viewers.value = (JSON.parse((message as MessageEvent).data) as { viewers: number }).viewers
    })
    heartbeatTimer = setInterval(() => {
      if (source.readyState === EventSource.OPEN && document.visibilityState === 'visible') {
        void fetch(`/api/live/events/${id}/viewers/heartbeat?client_id=${encodeURIComponent(token)}`, {
          method: 'POST', cache: 'no-store',
        }).catch(() => {})
      }
    }, 4000)
  }

  function visibilityChanged() {
    if (hiddenTimer) { clearTimeout(hiddenTimer); hiddenTimer = null }
    if (document.visibilityState === 'hidden') {
      hiddenTimer = setTimeout(disconnect, 60_000)
    } else if (!stream) {
      connect()
    }
  }

  onMounted(() => {
    connect()
    document.addEventListener('visibilitychange', visibilityChanged)
    window.addEventListener('pagehide', disconnect)
  })
  onUnmounted(() => {
    if (hiddenTimer) clearTimeout(hiddenTimer)
    document.removeEventListener('visibilitychange', visibilityChanged)
    window.removeEventListener('pagehide', disconnect)
    disconnect()
  })
  return { viewers, connected }
}
