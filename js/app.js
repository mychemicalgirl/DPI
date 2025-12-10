document.addEventListener('DOMContentLoaded', ()=> {
  const newBtn = document.getElementById('new-assignment')
  const search = document.getElementById('search-verbale')
  const assignmentsList = document.getElementById('assignments-list')
  const loginBtn = document.getElementById('btn-login')
  const logoutBtn = document.getElementById('btn-logout')
  const userDisplay = document.getElementById('user-display')
  const modalLogin = document.getElementById('modal-login')
  const modalAssign = document.getElementById('modal-assign')
  const formLogin = document.getElementById('form-login')
  const formAssign = document.getElementById('form-assign')
  const closeLogin = document.getElementById('close-login')
  const closeAssign = document.getElementById('close-assign')

  async function fetchAssignments(){
    try{
      const res = await fetch('/api/assignments')
      const data = await res.json()
      assignmentsList.innerHTML = ''
      data.forEach(a => {
        const li = document.createElement('li')
        li.textContent = `${a.assignee} — ${a.dpi_item} (${a.assigned_at.split('T')[0]})`
        assignmentsList.appendChild(li)
      })
    }catch(err){
      console.error('Errore fetching assignments',err)
    }
  }

  async function fetchVerbals(){
    try{
      const res = await fetch('/api/verbals')
      const data = await res.json()
      const verbList = document.getElementById('verbals-list')
      if(verbList){
        verbList.innerHTML = ''
        data.forEach(v=>{
          const li = document.createElement('li')
          const a = document.createElement('a')
          a.href = `/uploads/${encodeURIComponent(v.filename)}`
          a.textContent = v.filename
          a.target = '_blank'
          li.appendChild(a)
          verbList.appendChild(li)
        })
      }
    }catch(err){
      console.error('Errore fetching verbals',err)
    }
  }

  // modal flow for assignment
  newBtn?.addEventListener('click', async ()=>{
    // if not logged in, open login
    const me = await fetch('/api/me')
    const meData = await me.json()
    if(!meData){
      openModal(modalLogin)
      return
    }
    openModal(modalAssign)
  })

  // assignment form submit
  formAssign?.addEventListener('submit', async (e)=>{
    e.preventDefault()
    const formData = new FormData(formAssign)
    const payload = {
      assignee: formData.get('assignee'),
      dpi_item: formData.get('dpi_item')
    }
    try{
      const res = await fetch('/api/assignments',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        credentials:'include',
        body:JSON.stringify(payload)
      })
      if(!res.ok){
        const err = await res.json()
        throw new Error(err.error || 'Errore')
      }
      closeModal(modalAssign)
      formAssign.reset()
      await fetchAssignments()
    }catch(err){
      alert('Errore: '+err.message)
    }
  })
  closeAssign?.addEventListener('click', ()=> closeModal(modalAssign))

  // upload form
  const formUpload = document.getElementById('form-upload')
  formUpload?.addEventListener('submit', async (e)=>{
    e.preventDefault()
    const input = document.getElementById('file-input')
    if(!input.files || input.files.length===0){ alert('Seleziona un file'); return }
    const fd = new FormData()
    fd.append('file', input.files[0])
    try{
      const res = await fetch('/api/verbals/upload', {method:'POST', body: fd, credentials:'include'})
      if(!res.ok){ const j = await res.json(); throw new Error(j.error||'Errore') }
      await fetchVerbals()
      input.value = ''
      alert('File caricato')
    }catch(err){ alert('Upload fallito: '+err.message) }
  })

  search?.addEventListener('input',(e)=>{
    const q = e.target.value.toLowerCase()
    const items = document.querySelectorAll('#verbals-list li')
    items.forEach(li=>{
      li.style.display = li.textContent.toLowerCase().includes(q)?'list-item':'none'
    })
  })

  // login modal flow
  loginBtn?.addEventListener('click', ()=> openModal(modalLogin))
  closeLogin?.addEventListener('click', ()=> closeModal(modalLogin))
  formLogin?.addEventListener('submit', async (e)=>{
    e.preventDefault()
    const fd = new FormData(formLogin)
    const payload = {username: fd.get('username'), password: fd.get('password')}
    try{
      const res = await fetch('/api/login', {method:'POST', headers:{'Content-Type':'application/json'}, credentials:'include', body:JSON.stringify(payload)})
      if(!res.ok) throw new Error('Credenziali errate')
      const user = await res.json()
      closeModal(modalLogin)
      formLogin.reset()
      await refreshAuth()
    }catch(err){
      alert('Login fallito')
    }
  })

  logoutBtn?.addEventListener('click', async ()=>{
    await fetch('/api/logout', {method:'POST', credentials:'include'})
    await refreshAuth()
  })

  function openModal(m){ if(m) m.setAttribute('aria-hidden','false') }
  function closeModal(m){ if(m) m.setAttribute('aria-hidden','true') }

  async function refreshAuth(){
    try{
      const res = await fetch('/api/me', {credentials:'include'})
      const u = await res.json()
      if(u){
        userDisplay.textContent = u.username
        loginBtn.style.display='none'
        logoutBtn.style.display='inline-block'
      }else{
        userDisplay.textContent='Non autenticato'
        loginBtn.style.display='inline-block'
        logoutBtn.style.display='none'
      }
    }catch(err){ console.error(err) }
  }

  // close modals on Escape
  document.addEventListener('keydown', (ev)=>{ if(ev.key==='Escape'){ closeModal(modalLogin); closeModal(modalAssign) } })

  // initial load
  refreshAuth()
  fetchAssignments()
  fetchVerbals()
})
