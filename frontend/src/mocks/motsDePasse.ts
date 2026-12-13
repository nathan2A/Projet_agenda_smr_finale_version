/**
 * Empreintes de mots de passe pour le faux backend (mode démonstration).
 *
 * Le vrai backend utilise bcrypt (app/security.py). Ici, dans le navigateur,
 * on utilise PBKDF2-SHA256 de la Web Crypto API, sur le même principe :
 *   - à la création : sel aléatoire + calcul de l'empreinte, seule l'empreinte est gardée ;
 *   - à la connexion : on recalcule l'empreinte du mot de passe saisi avec le même sel
 *     et on la compare à celle enregistrée.
 * Une empreinte est à sens unique : on ne « déchiffre » jamais un mot de passe.
 *
 * Format stocké : « pbkdf2$<itérations>$<sel base64>$<empreinte base64> ».
 */

const ITERATIONS = 100_000;
const OCTETS_SEL = 16;
const OCTETS_EMPREINTE = 32;

const versBase64 = (octets: Uint8Array) => btoa(String.fromCharCode(...octets));
const depuisBase64 = (texte: string) => Uint8Array.from(atob(texte), (c) => c.charCodeAt(0));

async function deriver(motDePasse: string, sel: Uint8Array, iterations: number): Promise<Uint8Array> {
  const cle = await crypto.subtle.importKey("raw", new TextEncoder().encode(motDePasse), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits(
    { name: "PBKDF2", hash: "SHA-256", salt: sel, iterations },
    cle,
    OCTETS_EMPREINTE * 8,
  );
  return new Uint8Array(bits);
}

/** Calcule l'empreinte d'un mot de passe (sel aléatoire à chaque appel). */
export async function hacherMotDePasse(motDePasse: string): Promise<string> {
  const sel = crypto.getRandomValues(new Uint8Array(OCTETS_SEL));
  const empreinte = await deriver(motDePasse, sel, ITERATIONS);
  return `pbkdf2$${ITERATIONS}$${versBase64(sel)}$${versBase64(empreinte)}`;
}

/** Vrai si le mot de passe saisi correspond à l'empreinte enregistrée. */
export async function verifierMotDePasse(motDePasse: string, enregistree: string): Promise<boolean> {
  const [algo, iterations, sel, attendue] = enregistree.split("$");
  if (algo !== "pbkdf2" || !iterations || !sel || !attendue) return false;
  const calculee = await deriver(motDePasse, depuisBase64(sel), Number(iterations));
  const reference = depuisBase64(attendue);
  if (calculee.length !== reference.length) return false;
  // Comparaison en temps constant : on parcourt toujours tous les octets
  let difference = 0;
  for (let i = 0; i < calculee.length; i++) difference |= calculee[i] ^ reference[i];
  return difference === 0;
}
