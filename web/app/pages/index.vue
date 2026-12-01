<script setup lang="ts">
import type { Club, EventPage } from '~/types/api'

const PAGE_SIZE = 6
// useState serializes the Tomsk date during SSR; hydration reuses that exact value.
const todayTomsk = useState('hw06-tomsk-date', () =>
  new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Tomsk', year: 'numeric', month: '2-digit', day: '2-digit',
  }).format(new Date()),
)
function addDays(date: string, days: number) {
  const [year, month, day] = date.split('-').map(Number)
  const future = new Date(Date.UTC(year!, month! - 1, day! + days))
  return future.toISOString().slice(0, 10)
}


const route = useRoute()
const config = useRuntimeConfig()

const clubId = computed(() => Number(route.query.club) || undefined)
const nextSevenDays = computed(() => route.query.days === '7')
const dateFrom = computed(() => nextSevenDays.value ? todayTomsk.value : undefined)
const dateTo = computed(() => nextSevenDays.value ? addDays(todayTomsk.value, 7) : undefined)
const page = computed(() => Math.max(1, Number(route.query.page) || 1))

const { data: clubs } = await useFetch<Club[]>('/api/clubs')

const { data: afisha, error } = await useFetch<EventPage>('/api/events', {
  query: { club_id: clubId, date_from: dateFrom, date_to: dateTo, page, size: PAGE_SIZE },
})

if (error.value) {
  throw createError({ status: 502, statusText: 'Bad Gateway', message: 'Не удалось загрузить афишу', fatal: true })
}

const pages = computed(() => Math.ceil((afisha.value?.total ?? 0) / PAGE_SIZE))

function afishaLink(club?: number, toPage = 1, days = nextSevenDays.value) {
  const query: Record<string, string> = {}
  if (club) query.club = String(club)
  if (days) query.days = '7'
  if (toPage > 1) query.page = String(toPage)
  return { path: '/', query }
}

const description = 'Лекции, турниры, кино и мастер-классы студенческих клубов. Записаться можно онлайн.'
useSeoMeta({
  title: 'Афиша',
  description,
  ogTitle: 'Афиша студенческих клубов · WEB-ОИС',
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogUrl: config.public.siteUrl,
  ogType: 'website',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <div>
    <h1>Афиша</h1>

    <nav class="filters" aria-label="Клубы">
      <NuxtLink :to="afishaLink()" class="chip" :class="{ 'chip--active': !clubId }">Все</NuxtLink>
      <NuxtLink
        v-for="club in clubs"
        :key="club.id"
        :to="afishaLink(club.id)"
        class="chip"
        :class="{ 'chip--active': club.id === clubId }"
      >
        {{ club.name }}
      </NuxtLink>
    </nav>

    <nav class="filters filters--dates" aria-label="Период">
      <NuxtLink :to="afishaLink(clubId, 1, false)" class="chip" :class="{ 'chip--active': !nextSevenDays }">Все даты</NuxtLink>
      <NuxtLink :to="afishaLink(clubId, 1, true)" class="chip" :class="{ 'chip--active': nextSevenDays }">Ближайшие 7 дней</NuxtLink>
    </nav>

    <p v-if="!afisha?.items.length" class="empty">Здесь пока пусто — загляните позже.</p>

    <div v-else class="grid">
      <EventCard v-for="event in afisha.items" :key="event.id" :event="event" />
    </div>

    <nav v-if="pages > 1" class="pager" aria-label="Страницы">
      <NuxtLink v-if="page > 1" :to="afishaLink(clubId, page - 1)">← Раньше</NuxtLink>
      <span>Страница {{ page }} из {{ pages }}</span>
      <NuxtLink v-if="page < pages" :to="afishaLink(clubId, page + 1)">Позже →</NuxtLink>
    </nav>
  </div>
</template>
