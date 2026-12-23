@@@ mods/asdev/hooks/store.ts
name: an unreadable store hides the band
expect: (fail) terminal: an unreadable store leaves the band up
<<<<<<< OLD
  } catch {
    return undefined
  }
======= NEW
  } finally {
  }
>>>>>>> END

@@@ mods/asdev/hooks/guards.ts
name: the owner list loses an item
expect: (fail) an item leaves the owner list
<<<<<<< OLD
  if (gone !== undefined) {
======= NEW
  if (false) {
>>>>>>> END

name: an agent ticks an item
expect: (fail) an item leaves the owner list
<<<<<<< OLD
  if (pairs.some(p => p.is?.ticked !== p.was.ticked) || added.some(i => i.ticked)) {
======= NEW
  if (false) {
>>>>>>> END

name: an HTML comment may hide an item
expect: (fail) an item leaves the owner list
<<<<<<< OLD
  if (comments(now) > comments(old)) {
======= NEW
  if (false) {
>>>>>>> END

name: any longer word passes as an added one
expect: (fail) an item leaves the owner list
<<<<<<< OLD
  return longer.startsWith(stem) && (longer.length === stem.length || ' (.!?;:,'.includes(longer[stem.length]))
======= NEW
  return longer.startsWith(stem)
>>>>>>> END

name: adding a line under an item is refused too
expect: (fail) an item leaves the owner list
<<<<<<< OLD
  for (const same of [(a: string, b: string) => a === b, extended]) {
======= NEW
  for (const same of [(a: string, b: string) => a === b]) {
>>>>>>> END
