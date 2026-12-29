const pages = {
  '/': ['Tidewell', 'Pumps that keep farms watered'],
  '/pumps': ['Pumps · Tidewell', 'Solar and diesel pumps for farms'],
  '/service': ['Service · Tidewell', 'Repairs within the week'],
  '/privacy': ['Privacy policy · Tidewell', 'How we use your data'],
};
const [title, h] = pages[location.pathname] ?? ['Not found · Tidewell', 'Page not found'];
document.title = title;
document.getElementById('root').innerHTML = `<header><img src="/tidewell-wordmark.png" width="295" height="50" alt="Tidewell"></header><main><h1>${h}</h1></main>`;
