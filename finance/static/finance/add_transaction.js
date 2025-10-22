async function loadCategories(){
  const res = await fetch('/finance/api/categories/');
  const data = await res.json();
  const sel = document.getElementById('category');
  const selInline = document.getElementById('category-inline');
  const noCats = document.getElementById('no-cats');
  sel.innerHTML = '<option value="">-- None --</option>';
  if(selInline) selInline.innerHTML = '<option value="">-- None --</option>';
  if(!data.categories || data.categories.length === 0){
    sel.classList.add('d-none');
    noCats.classList.remove('d-none');
    return;
  }
  noCats.classList.add('d-none');
  sel.classList.remove('d-none');
  for(const c of data.categories){
    const opt = document.createElement('option'); opt.value = c.id; opt.textContent = c.name; sel.appendChild(opt);
    if(selInline){ const opt2 = document.createElement('option'); opt2.value = c.id; opt2.textContent = c.name; selInline.appendChild(opt2); }
  }
}

document.getElementById('txform').addEventListener('submit', async (e)=>{
  e.preventDefault();
  const form = e.target;
  const fd = new FormData(form);
  // map category name to id is not implemented; send no category_id for simplicity
  const payload = new URLSearchParams();
  for(const pair of fd) payload.append(pair[0], pair[1]);
  // Ensure checkbox presence
  const isIncomeElem = document.getElementById('is_income');
  if(isIncomeElem && isIncomeElem.checked){ payload.append('is_income','on'); }
  const res = await fetch('/finance/api/add_transaction/', {
    method: 'POST', body: payload, credentials: 'same-origin', headers: {'X-CSRFToken': getCookie('csrftoken'), 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8'}
  });
  if(res.ok){ document.getElementById('msg').innerText='Transaction added.'; form.reset(); } else { document.getElementById('msg').innerText='Error adding transaction'; }
});

// csrf helper
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

loadCategories();

// default categories are created automatically by the API when none exist

// Open modal
document.getElementById('open-add-category-modal').addEventListener('click', ()=>{
  const modalEl = document.getElementById('addCategoryModal');
  const modal = new bootstrap.Modal(modalEl);
  modal.show();
});

// Create category from modal
document.getElementById('modal-create-cat-btn').addEventListener('click', async (e)=>{
  e.preventDefault();
  const name = document.getElementById('modal-cat-name').value.trim();
  const feedback = document.getElementById('modal-cat-msg');
  if(!name){ feedback.innerText = 'Name required'; return; }
  const payload = new URLSearchParams(); payload.append('name', name);
  const res = await fetch('/finance/api/add_category/', {method:'POST', body: payload, credentials: 'same-origin', headers: {'X-CSRFToken': getCookie('csrftoken'), 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8'}});
  if(res.ok){
    let body = null;
    try{ body = await res.json(); } catch(err){ console.error('Failed parsing JSON', err); feedback.innerText='Created but invalid response'; }
    console.log('Create category response', body);
    await loadCategories();
    // small delay to ensure DOM updated
    await new Promise(r=>setTimeout(r, 50));
    // select the new category
    const newId = body && body.category ? String(body.category.id) : null;
    if(newId){
      const sel = document.getElementById('category');
      if(sel){ sel.value = newId; }
    }
    feedback.innerText = 'Category created.';
    // hide modal
    const modalEl = document.getElementById('addCategoryModal');
    const modal = bootstrap.Modal.getInstance(modalEl);
    if(modal) modal.hide();
  } else {
    const txt = await res.text().catch(()=>null);
    console.error('Error creating category', res.status, txt);
    feedback.innerText = 'Error creating category: '+(txt||res.status);
  }
});
