'use strict'
const byId = id => document.getElementById(id)
const root = document.documentElement
const pressed = (el,on) => el.setAttribute('aria-pressed',String(on))
function group(id, onChange) {
  const buttons = [...byId(id).querySelectorAll('button')]
  buttons.forEach((button,index) => button.addEventListener('click',() => {
    buttons.forEach((el,i) => pressed(el,i===index))
    onChange(index)
  }))
}
function toggle(id,onChange) {
  const b = byId(id)
  b.addEventListener('click',() => {
    const on = b.getAttribute('aria-pressed')!=='true'
    pressed(b,on)
    onChange(on)
  })
}
function showRange(el) {
  const fraction = (Number(el.value)-Number(el.min))/(Number(el.max)-Number(el.min))
  el.style.setProperty('--pct',(fraction*100)+'%')
}
const weight = byId('weight'), size = byId('size'), box = byId('edit')
const samples = [
  ['Gửi từ Hà Nội',800,106,false],
  ['Ấm ức, ngỡ ngàng, thảnh thơi.\nTết Ất Tỵ, những chuyến đi.',665,57,false],
  ['Tháng này, nhóm mình đã làm được gì?\n12 trong 18 việc đã xong. Còn 2 việc đến hạn hôm nay.',535,24,false],
  ['Tàu qua cầu lúc sáu giờ mười. Mình biết vì hôm nào bà cũng dặn ra ban công cất quần áo trước khi tàu đến. Vậy mà lần nào mình cũng đứng lại, tay ôm một chồng áo còn ấm, chờ toa cuối khuất sau mái nhà bên kia sông.',430,26,false]
]
let mode=0, userSize=false
function refresh(){
  const w=Number(weight.value), s=Number(size.value)
  const it=byId('slant').getAttribute('aria-pressed')==='true'
  const style=({400:'Regular',500:'Medium',600:'SemiBold',700:'Bold',800:'ExtraBold'})[w] || String(w)
  root.style.setProperty('--weight',w)
  root.style.setProperty('--size',s+'px')
  root.style.setProperty('--slant',it ? 'italic':'normal')
  root.style.setProperty('--track',s>=44?'-.016em':s>=24?'-.008em':'0')
  byId('showWeight').textContent=String(w)
  byId('showSize').textContent=s+' px'
  size.setAttribute('aria-valuetext',s+' px')
  byId('caption').textContent=style + (it ? ' Italic':'')
  showRange(weight)
  showRange(size)
}
function fit(){
  const holder = document.querySelector(innerWidth<=670 ? '.controlbar':'.presets')
  if (byId('reset').parentElement!==holder) holder.append(byId('reset'))
  if (userSize || byId('go').hidden) return
  const available=byId('card').clientWidth
  const compact=innerWidth<=670
  const ratio = mode===0 ? (compact ? .156 : .108) : mode===1 ? .063 : .059
  const min = mode===0 ? 28 : mode===1 ? 23 : 18
  size.value=String(Math.min(samples[mode][2],Math.max(min,Math.floor(available*ratio))))
  refresh()
}
function preset(i){
  mode=i
  userSize=false
  box.textContent=samples[i][0]
  weight.value=String(samples[i][1])
  pressed(byId('slant'),samples[i][3])
  byId('card').classList.toggle('plain',mode!==0)
  byId('card').classList.toggle('paragraph',mode>1)
  const choices=[...byId('choices').querySelectorAll('button')]
  choices.forEach((el,k)=>pressed(el,i===k))
  fit()
}
group('choices',preset)
byId('reset').addEventListener('click',()=>preset(mode))
weight.addEventListener('input',refresh)
size.addEventListener('input',()=>{userSize=true;refresh()})
toggle('slant',refresh)
toggle('light',value=>root.classList.toggle('dark',value))
box.addEventListener('input',()=>{
  byId('choices').querySelectorAll('button').forEach(el=>pressed(el,false))
})
box.addEventListener('blur',()=>{if(!box.textContent.trim()) box.replaceChildren()})
box.addEventListener('paste',e=>{
  // Keep the sample typographic, even in browsers without plaintext-only.
  if (box.contentEditable==='plaintext-only') return
  e.preventDefault()
  const selection=window.getSelection()
  if(!selection || !selection.rangeCount)return
  const range=selection.getRangeAt(0)
  range.deleteContents()
  const text=document.createTextNode(e.clipboardData.getData('text/plain'))
  range.insertNode(text)
  range.setStartAfter(text)
  range.collapse(true)
  selection.removeAllRanges()
  selection.addRange(range)
  box.dispatchEvent(new Event('input'))
})
if (box.contentEditable!=='plaintext-only') box.contentEditable='true'
window.addEventListener('resize',fit)
function alphabet(i){
  const tbl=byId('letters')
  tbl.replaceChildren()
  const letters=i===0?'aăâeêioôơuưy':'AĂÂEÊIOÔƠUƯY'
  for(const c of letters) {
    const row=document.createElement('tr')
    for(const mark of ['','\u0300','\u0301','\u0309','\u0303','\u0323']){
      const cell=document.createElement('td')
      cell.textContent=(c+mark).normalize('NFC')
      row.append(cell)
    }
    tbl.append(row)
  }
}
group('cases',alphabet)
toggle('tableItalic',it=>root.style.setProperty('--table-style',it?'italic':'normal'))
const tw=byId('tableWeight')
tw.addEventListener('input',()=>{
  byId('tw').textContent=tw.value
  root.style.setProperty('--table-w',tw.value)
  showRange(tw)
})
showRange(tw)
alphabet(0)
@@COMPARE_JS@@
const nav=[...document.querySelectorAll('nav a')]
function switchPane(){
  const id=nav.find(a=>a.hash===location.hash)?.hash.slice(1) || 'go'
  for(const a of nav) {
    const here=a.hash==='#'+id
    if(here)a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
    byId(a.hash.slice(1)).hidden=!here
  }
  if(id==='go')fit()
  window.scrollTo(0,0)
}
window.addEventListener('hashchange',switchPane)
nav.forEach(a=>a.addEventListener('click',e=>{
  if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return
  e.preventDefault()
  if(location.hash===a.hash)switchPane()
  else location.hash=a.hash
}))
preset(0)
switchPane()
