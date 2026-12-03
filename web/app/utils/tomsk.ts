/** Parse ISO datetime using the Asia/Tomsk clock, not the browser timezone. */
export function tomskFields(iso: string) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Tomsk', year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).formatToParts(new Date(iso))
  const part = (key: string) => parts.find(x => x.type === key)?.value ?? ''
  return { date: `${part('year')}-${part('month')}-${part('day')}`, time: `${part('hour')}:${part('minute')}` }
}
export function tomskIso(date: string, time: string) {
  return `${date}T${time}:00+07:00`
}
