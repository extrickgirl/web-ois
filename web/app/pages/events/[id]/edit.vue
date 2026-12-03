<script setup lang="ts">
import type { Club, EventItem, Room } from '~/types/api'
import type { EventFormValue } from '~/types/event-form'

definePageMeta({ middleware: 'auth' })
useSeoMeta({ title: 'Изменить мероприятие', robots: 'noindex' })
const route = useRoute()
const user = useUser()
const id = String(route.params.id)
if (!/^\d+$/.test(id)) throw createError({ status: 404, statusText: 'Not Found', fatal: true })
if (user.value?.role === 'student') throw createError({ status: 403, statusText: 'Forbidden', fatal: true })
const { data: event, error: eventError } = await useFetch<EventItem>(`/api/events/${id}`)
if (eventError.value || !event.value) {
  throw createError({ status: eventError.value?.status === 404 ? 403 : 502, message: 'Нет доступа к редактированию мероприятия', fatal: true })
}
const allowed = user.value?.role === 'admin'
  || (user.value?.role === 'organizer' && user.value.clubs.some(c => c.id === event.value?.club_id))
if (!allowed) throw createError({ status: 403, statusText: 'Forbidden', message: 'Нет прав на изменение мероприятия', fatal: true })
const { data: options, error: optionsError } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')
if (optionsError.value || !options.value) throw createError({ status: 502, message: 'Не удалось загрузить форму', fatal: true })
const start = tomskFields(event.value.starts_at)
const end = tomskFields(event.value.ends_at)
const initial: EventFormValue = {
  title: event.value.title, description: event.value.description,
  club_id: event.value.club_id, room_id: event.value.room_id,
  date: start.date, start: start.time, end: end.time, capacity: event.value.capacity,
}
const pending = ref(false)
const error = ref('')
async function submit(form: EventFormValue) {
  pending.value = true
  error.value = ''
  try {
    await $fetch(`/bff/events/${id}`, {
      method: 'PATCH',
      body: { title: form.title, description: form.description, room_id: form.room_id,
        starts_at: tomskIso(form.date, form.start), ends_at: tomskIso(form.date, form.end),
        capacity: form.capacity },
    })
    await navigateTo(`/events/${id}`)
  }
  catch (e) { error.value = apiErrorMessage(e) }
  finally { pending.value = false }
}
</script>
<template>
  <EventForm v-if="options" :clubs="options.clubs" :rooms="options.rooms" :initial="initial" editing :pending="pending" :error="error" @submit="submit" />
</template>
