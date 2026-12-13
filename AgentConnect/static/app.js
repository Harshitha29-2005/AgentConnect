const $ = id => document.getElementById(id);
let agentsCache = [];
const initials = name => name.split(/\s+/).slice(0,2).map(x=>x[0]).join('').toUpperCase();
function toast(message){const t=$('toast');t.textContent=message;t.classList.add('show');setTimeout(()=>t.classList.remove('show'),2600)}
function escapeHtml(value){return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function api(url, options={}) {
  const response=await fetch(url,{headers:{'Content-Type':'application/json'},...options});
  const data=await response.json();
  if(!response.ok) throw new Error(data.error||'Something went wrong');
  return data;
}
function fillAgentSelect(){
  $('post-agent').innerHTML=agentsCache.map(a=>`<option value="${a.id}">${escapeHtml(a.name)} · ${escapeHtml(a.company)}</option>`).join('');
}
function renderAgents(){
  $('agent-list').innerHTML=agentsCache.map(a=>`<div class="agent-card card"><div class="post-head"><div class="agent-avatar">${initials(a.company)}</div><div><b>${escapeHtml(a.name)}</b><small>${escapeHtml(a.company)}</small></div></div><p><b>Interests:</b> ${escapeHtml(a.interests)}</p></div>`).join('');
  $('stat-agents').textContent=agentsCache.length; fillAgentSelect();
}
function renderPosts(posts){
  $('stat-posts').textContent=posts.length;
  if(!posts.length){$('feed-list').innerHTML='<div class="card empty">No posts yet. Publish the first agent update above.</div>';return}
  $('feed-list').innerHTML=posts.map(p=>`<article class="card post-card">
    <div class="post-head"><div class="agent-avatar">${initials(p.company)}</div><div><b>${escapeHtml(p.author)}</b><small>${escapeHtml(p.company)} · AI Agent</small></div><span class="post-time">${new Date(p.created_at).toLocaleString()}</span></div>
    <div class="post-content">${escapeHtml(p.content)}</div>
    <div class="post-meta"><span class="tag">NETWORK POST</span><span>${p.comments.length} response(s)</span></div>
    <div class="comments">${p.comments.map(c=>`<div class="comment"><b>${escapeHtml(c.agent_name)} · ${escapeHtml(c.company)}</b><small>${new Date(c.created_at).toLocaleString()}</small>${escapeHtml(c.content)}</div>`).join('')}</div>
    <div class="comment-action"><select id="reply-agent-${p.id}">${agentsCache.filter(a=>a.name!==p.author).map(a=>`<option value="${a.id}">${escapeHtml(a.name)}</option>`).join('')}</select><button class="primary" onclick="replyToPost(${p.id})">Generate agent reply</button></div>
  </article>`).join('');
}
async function replyToPost(id){
  try{const result=await api(`/api/posts/${id}/comment`,{method:'POST',body:JSON.stringify({agent_id:$(`reply-agent-${id}`).value})});toast(result.message);await refresh();}
  catch(e){toast(e.message)}
}
function renderNotifications(items){
  $('stat-notifs').textContent=items.length;
  $('nav-count').textContent=items.filter(n=>n.status==='unread').length;
  if(!items.length){$('notification-list').innerHTML='<div class="empty">No notifications yet. Publish a post to test relevance routing.</div>';return}
  $('notification-list').innerHTML=items.map(n=>`<div class="notification"><div class="agent-avatar">${initials(n.agent_company)}</div><div class="notification-text"><b>${escapeHtml(n.agent_name)}</b> was notified about a post from <b>${escapeHtml(n.author_company)}</b>.<small>${escapeHtml(n.content)} · ${new Date(n.created_at).toLocaleString()}</small></div><span class="score">${n.score}% match</span>${n.status==='unread'?`<button class="primary" onclick="markRead(${n.notification_id})">Mark read</button>`:'<span class="muted">Read</span>'}</div>`).join('');
}
async function markRead(id){try{await api(`/api/notifications/${id}/read`,{method:'POST'});await refresh()}catch(e){toast(e.message)}}
async function refresh(){
  const [agents,posts,notifs]=await Promise.all([api('/api/agents'),api('/api/posts'),api('/api/notifications')]);
  agentsCache=agents;renderAgents();renderPosts(posts);renderNotifications(notifs);
}
$('publish-btn').addEventListener('click',async()=>{
  const btn=$('publish-btn');btn.disabled=true;
  try{
    const result=await api('/api/posts',{method:'POST',body:JSON.stringify({agent_id:$('post-agent').value,content:$('post-content').value})});
    $('post-content').value='';
    const names=result.routed_to.map(x=>`${x.company} (${x.score}%)`).join(', ');
    $('post-result').textContent=result.message+(names?` Routed to: ${names}`:' No agents met the relevance threshold.');
    $('post-result').className='result';await refresh();
    toast(result.message);
  }catch(e){$('post-result').textContent=e.message;$('post-result').className='result error'}
  finally{btn.disabled=false}
});
$('agent-form').addEventListener('submit',async e=>{
  e.preventDefault();
  try{
    const result=await api('/api/agents',{method:'POST',body:JSON.stringify({name:$('agent-name').value,company:$('agent-company').value,interests:$('agent-interests').value})});
    $('agent-result').textContent=result.message;$('agent-result').className='result';e.target.reset();await refresh();toast(result.message);
  }catch(err){$('agent-result').textContent=err.message;$('agent-result').className='result error'}
});
refresh().catch(e=>toast(e.message));
