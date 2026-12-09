// guía: Los límites de intentos: cuántas cuentas se crean y cuántas contraseñas se prueban desde una IP.
/**
 * Límites de intentos para el registro y el login, contados en la memoria del proceso.
 *
 * - Registro: 10 cuentas por hora desde una misma IP (frena a un programa que crea miles).
 * - Login: 5 intentos fallidos por minuto desde una IP y 20 por hora a una misma cuenta (frena
 *   a quien prueba contraseñas). Entrar bien no cuenta: muchas personas desde la misma red
 *   (un aula, una oficina) no se bloquean entre sí.
 * Pasado un límite, la API responde 429 con un mensaje y Retry-After (cuántos segundos esperar).
 *
 * Se cuentan en la memoria del servidor de Next.js: con varias réplicas, cada una cuenta por su lado
 * y al reiniciar se borra. Para un límite común, guardalos en un almacén compartido (Redis o
 * la base de datos).
 */
import { createHash } from 'node:crypto';
import { isIP } from 'node:net';

/**
 * Cuántos proxies hay delante: NUM_PROXIES si está en el .env o en las variables; si no, 1 en
 * Railway (que pone RAILWAY_ENVIRONMENT_NAME en todos los servicios) y 0 en cualquier otro lado.
 *
 * @param {Record<string, string | undefined>} [entorno]
 * @returns {number}
 */
export function numProxies(entorno = process.env) {
  const valor = (entorno.NUM_PROXIES ?? '').trim();
  if (valor) return Number(valor);
  return entorno.RAILWAY_ENVIRONMENT_NAME ? 1 : 0;
}

/**
 * La IP de quien pide, una que no se pueda inventar.
 * - Con un proxy delante (en Railway, o NUM_PROXIES=1): X-Real-IP, que el proxy
 *   de Railway pisa con la IP real.
 * - Sin proxies (NUM_PROXIES=0, en tu PC), o si X-Real-IP falta o no es una IP: Next.js no da la
 *   dirección de la conexión, así que todos esos pedidos cuentan juntos ("local").
 * - X-Forwarded-For nunca: Railway lo reenvía tal como lo manda quien pide (se puede inventar).
 *
 * @param {Request} request
 * @returns {string}
 */
export function ipReal(request) {
  if (numProxies() > 0) {
    const cabecera = (request.headers.get('x-real-ip') ?? '').trim();
    if (isIP(cabecera)) return cabecera;
  }
  return 'local';
}

/**
 * La cuenta, sin mayúsculas y con hash (en la memoria no quedan nombres de usuario).
 * @param {string} username
 */
export function claveDeCuenta(username) {
  return createHash('sha256').update(username.trim().toLowerCase()).digest('hex');
}

/** Hasta `cantidad` intentos cada `segundos`, por clave (una IP o una cuenta). */
export class Limite {
  /** @type {Map<string, number[]>} */
  #intentos = new Map();

  /**
   * @param {number} cantidad
   * @param {number} segundos
   */
  constructor(cantidad, segundos) {
    this.cantidad = cantidad;
    this.segundos = segundos;
  }

  /**
   * @param {string} clave
   * @param {number} ahora
   * @returns {number[]}
   */
  #vigentes(clave, ahora) {
    const desde = ahora - this.segundos * 1000;
    return (this.#intentos.get(clave) ?? []).filter((momento) => momento > desde);
  }

  /**
   * 0 si puede seguir; si no, cuántos segundos faltan para que se libere un intento.
   * @param {string} clave
   */
  espera(clave) {
    const ahora = Date.now();
    const intentos = this.#vigentes(clave, ahora);
    if (intentos.length < this.cantidad) return 0;
    return Math.max(1, Math.ceil(((intentos[0] ?? ahora) + this.segundos * 1000 - ahora) / 1000));
  }

  /** @param {string} clave */
  anotar(clave) {
    const ahora = Date.now();
    if (this.#intentos.size > 10_000) {
      // Que la memoria no crezca sin fin: se olvidan las claves sin intentos vigentes.
      for (const vieja of this.#intentos.keys()) if (!this.#vigentes(vieja, ahora).length) this.#intentos.delete(vieja);
    }
    this.#intentos.set(clave, [...this.#vigentes(clave, ahora), ahora]);
  }

  /** Borra lo contado (lo usan los tests). */
  reiniciar() {
    this.#intentos.clear();
  }
}

export const REGISTRO_POR_IP = new Limite(10, 60 * 60);
export const LOGIN_POR_IP = new Limite(5, 60);
export const LOGIN_POR_CUENTA = new Limite(20, 60 * 60);

/**
 * @typedef {[Limite, string][]} Limites
 * Si alguno de los límites (con su clave) ya se alcanzó, la respuesta 429; si no, null.
 * @param {Limites} limites
 * @param {string} mensaje
 * @returns {Response | null}
 */
export function frenar(limites, mensaje) {
  const espera = Math.max(...limites.map(([limite, clave]) => limite.espera(clave)));
  if (!espera) return null;
  return Response.json({ detail: mensaje }, { status: 429, headers: { 'Retry-After': String(espera) } });
}

export function reiniciarTodos() {
  for (const limite of [REGISTRO_POR_IP, LOGIN_POR_IP, LOGIN_POR_CUENTA]) limite.reiniciar();
}
