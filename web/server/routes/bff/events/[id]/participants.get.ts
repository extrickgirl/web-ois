type Participant = { user_id: number, full_name: string, email: string, created_at: string }
export default defineEventHandler(async (event) => {
  setHeader(event, 'Cache-Control', 'private, no-store')
  const id = idParam(event)
  const answer = await callApi<Participant[]>(event, `/api/events/${id}/registrations`)
  if (answer.status !== 200) {
    setResponseStatus(event, answer.status)
    return answer.data
  }
  return answer.data.map(({ user_id, full_name, created_at }) => ({ user_id, full_name, created_at }))
})
