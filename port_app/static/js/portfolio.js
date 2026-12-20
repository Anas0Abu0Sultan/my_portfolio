(() => {
    document.documentElement.classList.add('has-js');
    const toggle = document.querySelector('.menu-toggle');
    const nav = document.querySelector('#site-nav');
    if (toggle && nav) {
        toggle.hidden = false;
        const close = () => {
            toggle.setAttribute('aria-expanded', 'false');
            nav.classList.remove('is-open');
        };
        toggle.addEventListener('click', () => {
            const expanded = toggle.getAttribute('aria-expanded') !== 'true';
            toggle.setAttribute('aria-expanded', String(expanded));
            nav.classList.toggle('is-open', expanded);
        });
        nav.addEventListener('click', (event) => {
            if (event.target.closest('a')) close();
        });
        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
                close();
                toggle.focus();
            }
        });
        document.addEventListener('click', (event) => {
            if (!event.target.closest('.header-inner')) close();
        });
        window.matchMedia('(min-width: 1061px)').addEventListener('change', close);
    }
    document.querySelectorAll('[data-confirm]').forEach((link) => {
        link.addEventListener('click', (event) => {
            if (!window.confirm(link.dataset.confirm)) event.preventDefault();
        });
    });
    const errorSummary = document.querySelector('[data-error-summary]');
    if (errorSummary) errorSummary.focus();
    if ('IntersectionObserver' in window) {
        const links = [...document.querySelectorAll('.site-nav a')];
        const sections = [...document.querySelectorAll('main .hero, main section[id]')]
            .filter((section) => section.classList.contains('hero') || links.some((link) => link.hash === `#${section.id}`));
        const visible = new Set();
        const observer = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) visible.add(entry.target);
                else visible.delete(entry.target);
            });
            const current = sections.find((section) => visible.has(section));
            links.forEach((link) => {
                if (current && current.id && link.hash === `#${current.id}`) link.setAttribute('aria-current', 'location');
                else link.removeAttribute('aria-current');
            });
        }, { rootMargin: '-15% 0px -55% 0px' });
        sections.forEach((section) => observer.observe(section));
    }
})();
