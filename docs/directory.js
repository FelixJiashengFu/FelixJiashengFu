'use strict';

const cards = [...document.querySelectorAll('article')].map(node => ({
  node,
  category: node.dataset.cat,
  website: Boolean(node.querySelector('.web')),
  fork: node.dataset.fork === '1',
  // Search both translations even when only one is visible.
  keywords: (node.querySelector('h2').textContent + ' ' + node.querySelector('p').textContent).toLowerCase(),
}));
const filters = [...document.querySelectorAll('[data-filter]')];
const search = document.querySelector('#search');
const language = document.querySelector('#language');
const params = new URLSearchParams(location.search);
let topic = filters.find(button => button.dataset.filter === params.get('topic'))?.dataset.filter || 'all';
let zh = ['zh', 'en'].includes(params.get('lang')) ? params.get('lang') === 'zh' : /^zh/i.test(navigator.language);

function localize() {
  document.documentElement.lang = zh ? 'zh-CN' : 'en';
  document.title = zh ? 'Jiasheng Fu · GitHub 项目目录' : 'Jiasheng Fu · GitHub projects';
  document.querySelector('.filters').setAttribute('aria-label', zh ? '筛选项目' : 'Filter projects');
  search.placeholder = zh ? '搜索项目名或关键词' : 'Search projects';
  search.setAttribute('aria-label', search.placeholder);
  document.querySelector('.help').href = 'https://docs.github.com/' + (zh ? 'zh' : 'en') +
    '/get-started/exploring-projects-on-github/saving-repositories-with-stars';
}

function show() {
  const terms = search.value.toLowerCase().trim().split(/\s+/);
  let count = 0;
  for (const card of cards) {
    const match = topic === 'all' || topic === card.category ||
      (topic === 'web' && card.website) || (topic === 'fork' && card.fork);
    card.node.hidden = !match || !terms.every(term => card.keywords.includes(term));
    if (!card.node.hidden) count++;
  }
  for (const button of filters) {
    button.setAttribute('aria-pressed', String(button.dataset.filter === topic));
  }
  document.querySelector('#count').textContent = zh
    ? count + ' 个公开项目'
    : count + (count === 1 ? ' public project' : ' public projects');
  document.querySelector('#empty').hidden = count > 0;
}

function updateAddress() {
  if (location.protocol === 'file:') return;
  const url = new URL(location.href);
  if (topic === 'all') url.searchParams.delete('topic');
  else url.searchParams.set('topic', topic);
  url.searchParams.set('lang', zh ? 'zh' : 'en');
  history.replaceState(null, '', url);
}

for (const button of filters) {
  button.addEventListener('click', () => {
    topic = button.dataset.filter;
    show();
    updateAddress();
  });
}
language.addEventListener('click', () => {
  zh = !zh;
  localize();
  show();
  updateAddress();
});
document.querySelector('#clear').addEventListener('click', () => {
  search.value = '';
  topic = 'all';
  show();
  updateAddress();
  search.focus();
});
search.addEventListener('input', show);
localize();
show();
document.querySelector('.tools').hidden = false;
language.hidden = false;
