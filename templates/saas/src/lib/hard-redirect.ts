/** Full page load, used after sign-out so nothing cached for the old user stays in the browser. */
export function hardRedirect(path: string) {
  window.location.assign(path);
}
