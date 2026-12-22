// Turns <span data-mail> into a normal email link. The address is put together here,
// so it is not in the page source for address harvesters to copy.
for (const span of document.querySelectorAll('[data-mail]')) {
  const address = ['steven', ['workingfromtheheart', 'com'].join('.')].join('@');
  const link = document.createElement('a');
  link.href = 'mailto:' + address;
  link.textContent = address;
  link.className = span.className;
  span.replaceWith(link);
}
