/* Keep the service CTA connected to the existing local installation order. */
(() => {
  'use strict';
  const page=document.querySelector('.cr-native-product');
  if (!page) return;
  page.querySelector('[data-product-service-order]')?.addEventListener('click',event => {
    const root=page.querySelector('.cr-native-price');
    root.dispatchEvent(new CustomEvent('catalog:product-order',{detail:{productId:event.currentTarget.dataset.productServiceOrder,mode:'install'}}));
  });
})();
