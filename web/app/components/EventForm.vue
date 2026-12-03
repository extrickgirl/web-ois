<script setup lang="ts">
import type { Club, Room } from '~/types/api'

import type { EventFormValue } from '~/types/event-form'

const props = defineProps<{
  clubs: Club[]
  rooms: Room[]
  initial?: EventFormValue
  editing?: boolean
  pending?: boolean
  error?: string
}>()
const emit = defineEmits<{ submit: [value: EventFormValue] }>()
const form = reactive<EventFormValue>(props.initial ? { ...props.initial } : {
  title: '', description: '', club_id: props.clubs.length === 1 ? props.clubs[0]!.id : null,
  room_id: null, date: '', start: '18:00', end: '20:00', capacity: 30,
})
const room = computed(() => props.rooms.find(r => r.id === form.room_id))
</script>

<template>
  <form class="form form--wide" @submit.prevent="emit('submit', { ...form })">
    <h1>{{ editing ? 'Изменить мероприятие' : 'Новое мероприятие' }}</h1>
    <label class="field"><span>Название</span><input v-model.trim="form.title" required minlength="3" maxlength="200"></label>
    <label class="field"><span>Описание</span><textarea v-model.trim="form.description" rows="4" maxlength="5000" /></label>
    <div class="form__row">
      <label class="field"><span>Клуб</span>
        <select v-model.number="form.club_id" required :disabled="editing">
          <option :value="null" disabled>Выберите клуб</option>
          <option v-for="club in clubs" :key="club.id" :value="club.id">{{ club.name }}</option>
        </select>
      </label>
      <label class="field"><span>Аудитория</span>
        <select v-model.number="form.room_id" required>
          <option :value="null" disabled>Выберите аудиторию</option>
          <option v-for="r in rooms" :key="r.id" :value="r.id">{{ r.name }} — до {{ r.capacity }} мест</option>
        </select>
      </label>
    </div>
    <div class="form__row">
      <label class="field"><span>Дата</span><input v-model="form.date" type="date" required></label>
      <label class="field"><span>Начало</span><input v-model="form.start" type="time" required></label>
      <label class="field"><span>Конец</span><input v-model="form.end" type="time" required></label>
      <label class="field"><span>Мест</span><input v-model.number="form.capacity" type="number" required min="1" :max="room?.capacity ?? 1000"></label>
    </div>
    <p class="form__hint">Время — по Томску (UTC+07:00).</p>
    <p v-if="error" class="form__error" role="alert">{{ error }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Сохраняем…' : editing ? 'Сохранить' : 'Создать' }}</button>
  </form>
</template>
