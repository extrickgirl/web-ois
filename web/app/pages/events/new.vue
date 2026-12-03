<script setup lang="ts">
import type { Club, Room, EventItem } from '~/types/api'
import type { EventFormValue } from '~/types/event-form'
definePageMeta({ middleware: 'organizer' })
useSeoMeta({ title: 'Новое мероприятие', robots: 'noindex' })
const { data: options } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')
const error = ref('')
const pending = ref(false)
async function submit(form: EventFormValue) {
  error.value = ''
  pending.value = true
  try {
    const created = await $fetch<EventItem>('/bff/events', {
      method: 'POST',
      body: { title: form.title, description: form.description, club_id: form.club_id,
        room_id: form.room_id, starts_at: tomskIso(form.date, form.start),
        ends_at: tomskIso(form.date, form.end), capacity: form.capacity },
    })
    await navigateTo(`/events/${created.id}`)
  }
  catch (e) { error.value = apiErrorMessage(e) }
  finally { pending.value = false }
}
</script>
<template>
  <EventForm v-if="options" :clubs="options.clubs" :rooms="options.rooms" :pending="pending" :error="error" @submit="submit" />
</template>
