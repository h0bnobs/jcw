(() => {
    const trigger = document.querySelector('.quick-open');
    const dialog = document.querySelector('.quick-search');
    const input = dialog.querySelector('input');
    const list = document.getElementById('quick-options');
    const pages = [...document.querySelectorAll('#navigation a')];
    const searches = [
        ['Films', term => '/?' + new URLSearchParams({type: 'movie', q: term})],
        ['TV shows', term => '/?' + new URLSearchParams({type: 'series', q: term})],
        ['Torrents', term => '/search?' + new URLSearchParams({query: term})],
    ];
    let index = 0;
    if (/Mac|iPhone|iPad/.test(navigator.platform)) trigger.querySelector('kbd').textContent = '⌘ K';

    function select(next) {
        const options = list.children;
        options[index]?.setAttribute('aria-selected', 'false');
        index = (next + options.length) % options.length;
        const selected = options[index];
        selected.setAttribute('aria-selected', 'true');
        input.setAttribute('aria-activedescendant', selected.id);
        selected.scrollIntoView({block: 'nearest'});
    }

    function addOption(label, href, origin, external = false) {
        const option = document.createElement('a');
        option.href = href;
        option.tabIndex = -1;
        option.setAttribute('role', 'option');
        const position = list.childElementCount;
        option.id = `quick-option-${position}`;
        if (external) {
            option.target = '_blank';
            option.rel = 'noopener noreferrer';
        }
        const text = document.createElement('span');
        text.textContent = label;
        option.append(origin.querySelector('svg').cloneNode(true), text);
        option.onpointermove = () => {
            if (index !== position) select(position);
        };
        option.onclick = () => dialog.close();
        list.append(option);
    }

    function render() {
        list.replaceChildren();
        const term = input.value.trim();
        for (const page of pages) {
            const label = page.dataset.label;
            if (label.toLowerCase().includes(term.toLowerCase())) {
                addOption(label, page.href, page, page.target === '_blank');
            }
        }
        if (term) {
            for (const [label, href] of searches) addOption(`${label} · ${term}`, href(term), trigger);
        }
        select(0);
    }

    function open() {
        input.value = '';
        dialog.showModal();
        input.focus();
        render();
    }
    trigger.onclick = open;
    dialog.querySelector('button').onclick = () => dialog.close();
    dialog.onclick = event => {
        if (event.target === dialog) dialog.close();
    };
    document.addEventListener('keydown', event => {
        if (!(event.metaKey || event.ctrlKey) || event.key.toLowerCase() !== 'k') return;
        if (document.querySelector('.modal-overlay.active')) return;
        event.preventDefault();
        if (!event.repeat) dialog.open ? dialog.close() : open();
    });
    input.addEventListener('input', render);
    input.addEventListener('keydown', event => {
        if (event.isComposing) return;
        if (event.key === 'Enter') {
            event.preventDefault();
            list.children[index].click();
        } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
            event.preventDefault();
            select(index + (event.key === 'ArrowDown' ? 1 : -1));
        }
    });
})();
