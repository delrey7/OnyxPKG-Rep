(function () {
  var catalog = document.getElementById('catalog-screen');
  var extras = document.getElementById('home-extras');
  var options = document.getElementById('options-screen');
  var tutorials = document.getElementById('tutorial-screen');
  var title = document.getElementById('librarytitle');

  function navigate() {
    var hash = location.hash;
    var screen = 'home';
    if (hash === '#catalogo') screen = 'explore';
    if (hash === '#favoritos') screen = 'favorites';
    if (hash === '#panel9') screen = 'options';
    if (hash === '#guia' || hash === '#tutorial-ftp') screen = 'tutorials';

    catalog.hidden = screen === 'options' || screen === 'tutorials';
    extras.hidden = screen !== 'home';
    options.hidden = screen !== 'options';
    tutorials.hidden = screen !== 'tutorials';

    Array.prototype.forEach.call(document.querySelectorAll('[data-screen]'), function (link) {
      if (link.getAttribute('data-screen') === screen) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
    if (!catalog.hidden) {
      var favoritesScreen = screen === 'favorites';
      title.textContent = favoritesScreen ? 'Favoritos' : 'Catálogo homebrew';
      mode(favoritesScreen ? 'favorites' : 'all', favoritesScreen ? 'Favoritos salvos neste navegador.' : '');
    }
    var target = hash && document.getElementById(hash.slice(1));
    if (hash === '#top' || hash === '#favoritos' || !hash) window.scrollTo(0, 0);
    else if (target) target.scrollIntoView();
  }

  window.openLinkedProject = function () {
    if (document.body.classList.contains('project8')) return;
    var match = /[?&]project=([^&]*)/.exec(location.search);
    if (!match) return;
    var name;
    try {
      name = decodeURIComponent(match[1].replace(/\+/g, ' '));
    } catch (error) {
      return;
    }
    var project = data.filter(function (item) { return item.n === name; })[0];
    if (!project) return;
    document.body.classList.add('project8');
    document.title = project.n + ' | PhantomNexo PKGS';
    openProject(project);
    document.getElementById('closemodal').onclick = function () {
      location.href = '/#catalogo';
    };
  };

  window.addEventListener('hashchange', navigate);
  document.querySelector('.dock').addEventListener('click', function (event) {
    var link = event.target;
    while (link !== this && link.tagName !== 'A') link = link.parentNode;
    if (link && link.hash === location.hash) navigate();
  });
  document.addEventListener('keydown', function (event) {
    if (event.key === '/' && catalog.hidden && document.getElementById('projectmodal').hidden) {
      if (/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) return;
      event.preventDefault();
      location.hash = 'catalogo';
      navigate();
      q.focus();
    }
  });
  navigate();
  openLinkedProject();
})();
