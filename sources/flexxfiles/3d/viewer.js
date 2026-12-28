// Rep Replay: shows one of the planned exercises. Only ids listed in data/exercises.json are ever fetched.
import { ExercisePlayer } from './player.js'

const $ = (id) => document.getElementById(id)
// the hub's easier-reading setting; this page loads none of the shared app script that applies it elsewhere
try {
  if (JSON.parse(localStorage.getItem('hub.prefs.v1'))?.easy === true) document.documentElement.setAttribute('data-easy', '')
} catch { /* no storage: keep the normal size */ }
const query = new URLSearchParams(location.search)
const id = query.get('e')
let body = query.get('body') === 'female' ? 'female' : 'male'
let player = null
let shares = []

const state = (name, text) => {
  document.body.dataset.state = name
  $('status').textContent = text
}

async function show() {
  delete document.body.dataset.state
  for (const sex of ['male', 'female']) $(sex).setAttribute('aria-pressed', String(sex === body))
  $('status').textContent = 'Loading...'
  try {
    if ((await player.load(id, body, shares)) === false) return
    state('ready', 'Drag the figure to turn it.')
  } catch (error) {
    if (error.name !== 'AbortError') state('failed', 'The 3D view could not load. Check the connection and reload.')
  }
}

function label() {
  $('play').textContent = player.playing ? 'Pause' : 'Play'
}

async function start() {
  const list = await (await fetch('data/exercises.json')).json()
  if (!Object.hasOwn(list, id)) return state('none', 'There is no 3D view for this exercise. Open it from a planned exercise in FlexxFiles.')
  const { name, muscles } = list[id]
  $('name').textContent = name
  $('muscles').textContent = 'Muscles worked: ' + muscles.map((m) => m.name).join(', ') + '.'
  shares = muscles.map((m) => m.share)
  $('view').hidden = false
  player = new ExercisePlayer($('view'), { data: 'data' })
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) player.pause()
  label()
  $('tools').hidden = false
  $('play').addEventListener('click', () => {
    if (player.playing) player.pause()
    else player.play()
    label()
  })
  for (const sex of ['male', 'female'])
    $(sex).addEventListener('click', () => {
      body = sex
      show()
    })
  await show()
}

start().catch(() => state('failed', 'The 3D view could not start in this browser.'))
