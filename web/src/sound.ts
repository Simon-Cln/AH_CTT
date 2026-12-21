// Crépitement discret pendant le contrôle : sa densité suit ce que le trait rencontre, comme un
// compteur. Tout est produit sur place par le navigateur ; aucun fichier son.

export class Crackle {
  private context: AudioContext | null = null;
  private grain: AudioBuffer | null = null;

  /** À appeler depuis un geste de l'utilisateur : les navigateurs n'autorisent le son qu'ainsi. */
  start(): void {
    if (this.context) {
      void this.context.resume();
      return;
    }
    const context = new AudioContext();
    const length = Math.round(context.sampleRate * 0.012);
    const grain = context.createBuffer(1, length, context.sampleRate);
    const data = grain.getChannelData(0);
    for (let k = 0; k < length; k++) data[k] = (Math.random() * 2 - 1) * Math.exp((-6 * k) / length);
    this.context = context;
    this.grain = grain;
  }

  stop(): void {
    void this.context?.suspend();
  }

  /** `count` réactions viennent d'apparaître : autant de grains, étalés sur un tiers de seconde. */
  tick(count: number): void {
    const context = this.context;
    if (!context || !this.grain || context.state !== "running") return;
    const grains = Math.min(14, Math.ceil(Math.sqrt(count)));
    for (let k = 0; k < grains; k++) {
      const source = context.createBufferSource();
      source.buffer = this.grain;
      source.playbackRate.value = 0.7 + Math.random() * 0.9;
      const filter = context.createBiquadFilter();
      filter.type = "bandpass";
      filter.frequency.value = 1800 + Math.random() * 2600;
      const gain = context.createGain();
      gain.gain.value = 0.05 + Math.random() * 0.05;
      source.connect(filter).connect(gain).connect(context.destination);
      source.start(context.currentTime + Math.random() * 0.33);
    }
  }
}
