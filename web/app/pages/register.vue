<script setup lang="ts">
import type { User } from '~/types/api'

const route = useRoute()
const user = useUser()
const fullName = ref('')
const email = ref('')
const password = ref('')
const errors = reactive({ full_name: '', email: '', password: '', general: '' })
const pending = ref(false)
const next = computed(() => {
  const value = String(route.query.next ?? '/')
  return value.startsWith('/') && !value.startsWith('//') && !value.startsWith('/\\') ? value : '/'
})

async function submit() {
  errors.full_name = errors.email = errors.password = errors.general = ''
  pending.value = true
  try {
    user.value = await $fetch<User>('/bff/register', {
      method: 'POST', body: { full_name: fullName.value, email: email.value, password: password.value },
    })
    await navigateTo(next.value)
  }
  catch (e) {
    const response = e as { status?: number, data?: { detail?: unknown, registered?: boolean } }
    if (response.data?.registered) {
      errors.general = String(response.data.detail)
      return
    }
    const detail = response.data?.detail
    if (response.status === 409) { errors.email = 'Этот email уже зарегистрирован'; return }
    if (Array.isArray(detail)) {
      for (const issue of detail as { loc?: string[], msg?: string }[]) {
        const field = issue.loc?.at(-1)
        if (field === 'email') errors.email = 'Проверьте адрес почты'
        else if (field === 'password') errors.password = 'Пароль — не короче 15 символов'
        else if (field === 'full_name') errors.full_name = 'Введите имя (не менее 2 символов)'
      }
      if (errors.email || errors.password || errors.full_name) return
    }
    errors.general = apiErrorMessage(e)
  }
  finally { pending.value = false }
}
useSeoMeta({ title: 'Регистрация', robots: 'noindex' })
</script>
<template>
  <form class="form" @submit.prevent="submit">
    <h1>Регистрация</h1>
    <label class="field"><span>Имя</span>
      <input v-model.trim="fullName" autocomplete="name" required minlength="2" :aria-invalid="!!errors.full_name">
      <small v-if="errors.full_name" class="form__error" role="alert">{{ errors.full_name }}</small>
    </label>
    <label class="field"><span>Email</span>
      <input v-model.trim="email" type="email" autocomplete="email" required :aria-invalid="!!errors.email">
      <small v-if="errors.email" class="form__error" role="alert">{{ errors.email }}</small>
    </label>
    <label class="field"><span>Пароль (не менее 15 символов)</span>
      <input v-model="password" type="password" autocomplete="new-password" minlength="15" required :aria-invalid="!!errors.password">
      <small v-if="errors.password" class="form__error" role="alert">{{ errors.password }}</small>
    </label>
    <p v-if="errors.general" class="form__error" role="alert">{{ errors.general }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Регистрируем…' : 'Зарегистрироваться' }}</button>
    <p><NuxtLink :to="{ path: '/login', query: route.query.next ? { next: String(route.query.next) } : {} }">Уже есть аккаунт? Войти</NuxtLink></p>
  </form>
</template>
