@@@ mods/asdev/hooks/guards.ts
name: a chat may write a You line
expect: (fail) only the owner writes a `You (` line
<<<<<<< OLD
    if (n === 0) {
======= NEW
    if (false) {
>>>>>>> END

name: a copied You line counts as already there
expect: (fail) only the owner writes a `You (` line
<<<<<<< OLD
    had.set(l, n - 1)
======= NEW
    had.set(l, n)
>>>>>>> END

name: any line starting You ( counts as the owner's
expect: (fail) only the owner writes a `You (` line
<<<<<<< OLD
const OWNER_YOU = /^\s*(?:[-*+]\s+)?You \(\d{4}-\d{2}-\d{2}\): /
======= NEW
const OWNER_YOU = /^\s*(?:[-*+]\s+)?You \(/
>>>>>>> END
