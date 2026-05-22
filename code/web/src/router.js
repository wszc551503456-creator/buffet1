import { createRouter, createWebHistory } from 'vue-router'
import Home from './views/Home.vue'
import PageView from './views/PageView.vue'
import CategoryView from './views/CategoryView.vue'
import GraphView from './views/GraphView.vue'
import ChatView from './views/ChatView.vue'

const routes = [
  { path: '/', name: 'home', component: Home },
  { path: '/page/:category/:slug', name: 'page', component: PageView },
  { path: '/category/:type', name: 'category', component: CategoryView },
  { path: '/graph', name: 'graph', component: GraphView },
  { path: '/chat', name: 'chat', component: ChatView },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
