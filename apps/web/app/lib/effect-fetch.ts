/** Avoid starting a request from an effect that has already been cleaned up
 * (including the React development Strict Mode setup/cleanup replay).
 * In-flight requests still cancel when the consumer goes away or changes scope.
 * No cache, no retries and no relaxation of response validation.
 */
export function fetchForEffect(input:RequestInfo|URL,signal:AbortSignal,timeoutMs:number,fetcher:typeof fetch=fetch):Promise<Response>{
 return Promise.resolve().then(()=>{
  signal.throwIfAborted();
  return fetcher(input,{signal:AbortSignal.any([signal,AbortSignal.timeout(timeoutMs)])});
 });
}
