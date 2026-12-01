<script setup lang="ts">
import type { Club, EventPage } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()
const slug = computed(() => String(route.params.slug))
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const PAGE_SIZE = 20

const { data: club, error: clubError } = await useFetch<Club>(() => `/api/clubs/slug/${encodeURIComponent(slug.value)}`)
if (clubError.value || !club.value) {
  const notFound = clubError.value?.statusCode === 404 || clubError.value?.status === 404
  throw createError({ statusCode: notFound ? 404 : 502, statusMessage: notFound ? 'Клуб не найден' : 'Ошибка API', fatal: true })
}

const { data: events, error: eventsError } = await useFetch<EventPage>('/api/events', {
  query: { club_id: computed(() => club.value?.id), page, size: PAGE_SIZE },
})
if (eventsError.value) {
  throw createError({ statusCode: 502, statusMessage: 'Не удалось получить мероприятия клуба', fatal: true })
}

const pages = computed(() => Math.ceil((events.value?.total ?? 0) / PAGE_SIZE))
const clubUrl = computed(() => `${config.public.siteUrl}/clubs/${slug.value}`)
const description = computed(() => club.value?.description || `Мероприятия клуба «${club.value?.name}»`)
useSeoMeta({
  title: () => club.value?.name,
  description,
  ogTitle: () => club.value?.name,
  ogDescription: description,
  ogImage: () => `${config.public.siteUrl}/og-default.png`,
  ogUrl: clubUrl,
  ogType: 'website',
  ogLocale: 'ru_RU',
})
</script>

<template>
  <div v-if="club">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <h1>{{ club.name }}</h1>
    <p class="club__description">{{ club.description }}</p>
    <h2>Мероприятия клуба</h2>
    <p v-if="!events?.items.length" class="empty">У клуба пока нет мероприятий</p>
    <div v-else class="grid">
      <EventCard v-for="event in events.items" :key="event.id" :event="event" />
    </div>
    <nav v-if="pages > 1" class="pager" aria-label="Страницы">
      <NuxtLink v-if="page > 1" :to="{ query: { page: page - 1 } }">← Раньше</NuxtLink>
      <span>Страница {{ page }} из {{ pages }}</span>
      <NuxtLink v-if="page < pages" :to="{ query: { page: page + 1 } }">Позже →</NuxtLink>
    </nav>
  </div>
</template>
