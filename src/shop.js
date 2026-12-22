// Selling your own perfume? Change these lines, then run: npm run build
export const SHOP = {
  whatsapp: '',                 // your number with country code, digits only, e.g. '2348012345678'. Empty: the buyer picks the chat.
  currency: '₦',
  sizes: [
    { ml: 30, price: 45000, note: 'For a handbag' },
    { ml: 50, price: 68000, note: 'For most people' },
    { ml: 100, price: 110000, note: 'For people who already know' },
  ],
  message: (ml, price) => `Hello, I would like to order Nine to Nine, ${ml} ml (${price}).`,
};
