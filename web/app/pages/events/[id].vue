<script setup lang="ts">
import type { EventItem } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()
const statuses = useLiveStatuses()
const { viewers } = useViewers(() => Number(route.params.id))

const { data: event, error, refresh } = await useFetch<EventItem>(() => `/api/events/${route.params.id}`)

// Keep the last successfully fetched event when an SSE-triggered refresh returns 404.
// A direct visit to an unpublished event still fails the initial access check below.
const visibleEvent = shallowRef<EventItem | null>(event.value)
watch(event, (value) => {
  if (value) visibleEvent.value = value
})
const currentStatus = computed(() => statuses.value[Number(route.params.id)] ?? visibleEvent.value?.status)

if (error.value) {
  const notFound = error.value.status === 404 || error.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого мероприятия нет' : 'Не удалось загрузить мероприятие',
    fatal: true,
  })
}

const STATUS: Record<string, string> = {
  pending: 'На модерации',
  rejected: 'Отклонено',
  cancelled: 'Отменено',
}

const when = computed(() =>
    visibleEvent.value ? `${formatDate(visibleEvent.value.starts_at)}, ${formatTimeRange(visibleEvent.value.starts_at, visibleEvent.value.ends_at)}` : '',
)

const description = computed(() =>
    visibleEvent.value ? `${when.value}, ${visibleEvent.value.room.name}. ${visibleEvent.value.description}` : '',
)

useSeoMeta({
  title: () => visibleEvent.value?.title,
  description,
  ogTitle: () => visibleEvent.value?.title,
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogImageWidth: 1200,
  ogImageHeight: 630,
  ogUrl: () => `${config.public.siteUrl}/events/${route.params.id}`,
  ogType: 'website',
  ogSiteName: 'WEB-ОИС',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <article v-if="visibleEvent" class="event">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <p class="card__club">{{ visibleEvent.club?.name }}</p>
    <h1>{{ visibleEvent.title }}</h1>

    <dl class="facts">
      <dt>Когда</dt>
      <dd>{{ when }}</dd>
      <dt>Где</dt>
      <dd>{{ visibleEvent.room?.name }}, {{ visibleEvent.room?.building }}</dd>
      <dt>Места</dt>
      <dd><SeatsLabel :event="visibleEvent" show-capacity /></dd>
    </dl>

    <p class="event__description">{{ visibleEvent.description }}</p>
    <p class="event__viewers">Сейчас смотрят: {{ viewers ?? '…' }}</p>
    <p v-if="currentStatus !== 'published'" class="event__status">{{ STATUS[currentStatus ?? ''] ?? 'Запись закрыта' }}. Запись недоступна.</p>

    <RegisterButton v-if="currentStatus === 'published'" :event="visibleEvent" @changed="refresh()" />
  </article>
</template>
