// Lead with Both: count book link clicks by placement with the site's existing
// Google Analytics 4 tag. No new provider, no personal data. Links work without
// this script; a click is not an order.
document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('a[data-book-place]') : null;
    if (!a || typeof gtag !== 'function') return;
    var outbound = a.hostname && a.hostname !== window.location.hostname;
    gtag('event', outbound ? 'book_retailer_click' : 'book_link_click', {
        placement: a.getAttribute('data-book-place'),
        page_path: window.location.pathname,
        link_url: a.href,
        transport_type: 'beacon'
    });
});
