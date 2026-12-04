import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
  const live = useLiveSeats()
  const statuses = useLiveStatuses()
  const connection = useLiveConnection()
  let source: EventSource | null = null
  let hiddenTimer: ReturnType<typeof setTimeout> | null = null

  function connect() {
    if (source || document.visibilityState === 'hidden') return
    connection.value = 'reconnecting'
    const stream = new EventSource('/api/live/seats')
    source = stream
    stream.addEventListener('open', () => { connection.value = 'connected' })
    stream.addEventListener('error', () => {
      connection.value = 'reconnecting'
      if (stream.readyState === EventSource.CLOSED && source === stream) {
        source = null
        if (document.visibilityState === 'visible') setTimeout(connect, 3000)
      }
    })
    stream.addEventListener('snapshot', (message) => {
      const updates = JSON.parse((message as MessageEvent).data) as SeatsUpdate[]
      live.value = Object.fromEntries(updates.map(item => [item.event_id, item.free_seats]))
      statuses.value = Object.fromEntries(updates.map(item => [item.event_id, item.status]))
      void refreshNuxtData()
    })
    stream.addEventListener('seats', (message) => {
      const update = JSON.parse((message as MessageEvent).data) as SeatsUpdate
      const previous = statuses.value[update.event_id]
      live.value = { ...live.value, [update.event_id]: update.free_seats }
      statuses.value = { ...statuses.value, [update.event_id]: update.status }
      if (previous !== update.status) void refreshNuxtData()
    })
  }

  function disconnect() {
    source?.close()
    source = null
    connection.value = 'reconnecting'
  }

  function visibilityChanged() {
    if (hiddenTimer !== null) { clearTimeout(hiddenTimer); hiddenTimer = null }
    if (document.visibilityState === 'hidden') {
      hiddenTimer = setTimeout(() => { hiddenTimer = null; disconnect() }, 60_000)
    } else {
      if (!source) connect()
    }
  }

  onNuxtReady(() => {
    connect()
    document.addEventListener('visibilitychange', visibilityChanged)
  })
})
