document.addEventListener('DOMContentLoaded',()=>{
  const newBtn=document.getElementById('new-assignment')
  const search=document.getElementById('search-verbale')
  newBtn?.addEventListener('click',()=>{
    alert('Apri form di nuova assegnazione (placeholder)')
  })
  search?.addEventListener('input',(e)=>{
    const q=e.target.value.toLowerCase()
    const items=document.querySelectorAll('.files li')
    items.forEach(li=>{
      li.style.display = li.textContent.toLowerCase().includes(q)?'list-item':'none'
    })
  })
})
