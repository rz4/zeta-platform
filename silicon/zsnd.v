// zsnd.v -- the Zeta sound engine, defined by zeta/audio.py: two pulses,
// a triangle, a 15-bit LFSR noise, mixed >>2 into one signed 16-bit
// stream at 48 kHz. One sample per `tick`; the cross holds the stream
// bit-equal to the Python engine.
//
// The 8 register words arrive over the write port once per frame (zeta_top
// latches AU_BASE.. after the VM runs); phase and LFSR persist, exactly
// like the Python engine's state.
`default_nettype none

// F58 dedicated stereo build. Upper 8 tables are a 512-pair FIFO.
module zsnd (
    input wire [31:0] pcm_data,
    input wire pcm_valid, pcm_play,
    output wire pcm_ready,
    (* noprune *) output reg [9:0] pcm_fill,
    (* noprune *) output reg pcm_starved,
    input  wire        clk,
    input  wire        rst_n,
    input  wire        reg_we,
    input  wire [4:0]  reg_idx,      // word index into AU_BASE..+31
    input  wire [31:0] reg_data,
    input  wire        tick,         // one 48 kHz sample step
    input  wire        frame_go,     // pulse: a new frame's events begin
    input  wire        phase_rst,    // spec.AU_RESET: a one-clock pulse at the
                                     // latch -- the synth's cold start (phases
                                     // 0, LFSR 1), before this frame's samples
    input  wire        ev_we,        // the event list's load port
    input  wire [7:0]  ev_a,         // 0 = count, then two words each
    input  wire [31:0] ev_d,
    // THE WAVE BANK's load port. Each voice owns a private table, so the
    // bank is resolved by the LOADER, not here: zeta_top walks the eight
    // pages once per frame and writes each channel the one its ctrl word
    // asked for. Selecting at load time rather than at read time is what
    // makes eight pages cost nothing -- read-time selection would want
    // every page in every channel, sixteen times the RAM, to answer a
    // question that only changes on a frame boundary.
    input  wire        wav_we,       // one word (four signed samples)...
    input  wire [3:0]  wav_ch,       // ...into THIS channel's table
    input  wire [5:0]  wav_a,
    input  wire [31:0] wav_d,
    // ON GLASS the ticks are ~900 clocks apart and a whole frame's
    // events drain between them. In the CROSS they arrive back to back,
    // one per clock, so the driver must be told to wait -- otherwise a
    // tick lands while an event is still pending and the two machines
    // diverge. Exact, and free when a frame carries no events.
    output wire        busy,
    input  wire        aud_rd,       // THE MIXER AS A SENSOR: readback
    input  wire [3:0]  aud_a,        // (spec.AUD_BASE)
    output wire [23:0] aud_q,
`ifdef F38_STEREO
    output reg signed [15:0] left, right,
`endif
    output reg signed [15:0] sample
);
  `include "params.vh"

  // THE SOUND IN TURN (build 127; docs/ZETA-1-DESIGN.md G0b). Each voice had
  // its own phase adder, its own volume product and its own leaf of a
  // sixteen-way sum, all on every clock, for a sample due every ~1,080.
  // Priced on the fit (exp/sndprice-125): eight voices cost 706 ALMs. Now a
  // voice's phase, step and next phase are words of logic memories, and
  // ONE adder, ONE product and ONE accumulator visit the sixteen in turn --
  // the round the wave tables already took. The stream is the same to the
  // bit: the cross holds it.
  (* ramstyle = "MLAB, no_rw_check" *) reg [23:0] phm [0:AU_CHANNELS-1];   // the phase, as the last sample left it
  (* ramstyle = "MLAB, no_rw_check" *) reg [23:0] incm [0:AU_CHANNELS-1];  // the step
  (* ramstyle = "MLAB, no_rw_check" *) reg [23:0] pnm [0:AU_CHANNELS-1];   // the next sample's phase (the round's)
  (* ramstyle = "MLAB, no_rw_check" *) reg signed [15:0] avm [0:AU_CHANNELS-1];   // ...and its contribution
  reg [AU_CHANNELS-1:0] coldv;      // spec.AU_RESET: this voice's phase reads zero until it is next written
  reg [3:0]  vol [0:AU_CHANNELS-1];
  reg [1:0]  duty [0:1];
  reg [14:0] lfsr;
  // ---- THE EVENT LIST (spec.AU_EV_BASE) --------------------------------
  // The cart sends a TIMELINE once a frame instead of a value, and this
  // walks a pointer through it as the samples go by. Sub-frame envelopes
  // with the frame contract untouched: 800 samples, sample-exact, and
  // identical on the law forever.
  // TWO MEMORIES, ONE READ PORT EACH. As one array read at 1+2p and 2+2p
  // in the same clock, the list was never a memory: Quartus built it from
  // about 2,500 registers and two wide multiplexers (the map report lists
  // evm~N as registers). An event's two words are read together and
  // written apart, so each gets its own MLAB: word 1+2k is evm0[k], word
  // 2+2k is evm1[k]. The count (word 0) was only ever a register.
  (* ramstyle = "MLAB, no_rw_check" *) reg [31:0] evm0 [0:AU_EV_MAX-1];
  (* ramstyle = "MLAB, no_rw_check" *) reg [31:0] evm1 [0:AU_EV_MAX-1];
  wire [7:0] ev_k = ev_a - 8'd1;
  reg [6:0]  ev_n;                  // events this frame, 0..AU_EV_MAX
  reg [6:0]  ev_cnt;                // the count, staged until the list is in
  reg [6:0]  ev_p;                  // how many have fired
  reg [9:0]  ev_s;                  // sample index within the frame

  // THE LOAD, AND WHY THE COUNT IS ARMED LAST. The loader walks words
  // 0..2*AU_EV_MAX into evm, count first. Latching ev_n from that first
  // word made the list live while it was still being written: ev_due
  // reads evm[1], which at that instant still holds the PREVIOUS frame's
  // offset -- or, on the first frame that has any events at all, ZERO.
  // Zero is <= ev_s, so the whole list fired at once against blank data
  // and ev_p reached ev_n before a single real event had landed. The
  // frame went silent and every gate downstream was measuring an
  // already-drained pointer.
  //   So ev_n stays 0 for the whole load and is armed on the LAST word.
  // A list is either entirely present or entirely absent; there is no
  // instant at which a half-written timeline is playable.
  always @(posedge clk) if (ev_we) begin
    if (ev_a != 8'd0 && !ev_k[0]) evm0[ev_k[6:1]] <= ev_d;
    if (ev_a != 8'd0 &&  ev_k[0]) evm1[ev_k[6:1]] <= ev_d;
    if (ev_a == 8'd0)
      ev_cnt <= (ev_d > AU_EV_MAX) ? AU_EV_MAX[6:0] : ev_d[6:0];
    ev_n <= (ev_a == 2 * AU_EV_MAX) ? ev_cnt : 7'd0;
  end
  wire [31:0] ev_w0 = evm0[ev_p[5:0]];
  wire [31:0] ev_w1 = evm1[ev_p[5:0]];
  wire        ev_due = (ev_p < ev_n) && (ev_w0[9:0] <= ev_s);
  wire [3:0]  ev_ch  = ev_w0[AU_EV_CH_SHIFT+3:AU_EV_CH_SHIFT];
  wire        ev_ctl = ev_w0[14];
  // ---- THE MIXER AS A SENSOR (spec.AUD_BASE) --------------------------
  // One word a voice, holding the sum of |contribution| across the
  // frame's samples, in the mixer's own units -- before the >>2 and
  // before the clamp, because those belong to the BUS and not to the
  // voice. It is the other half of VIS_BASE, and the term that closes
  // Wn+1 = f(Wn, An, VIS, AUD).
  //
  // THE MIXER IS PARALLEL: all sixteen av[] exist on the same clock, so
  // sixteen accumulators would be sixteen adders and sixteen registers.
  // Instead one adder walks them, sixteen clocks a sample, which fits
  // because the ticks are ~900 clocks apart on glass.
  //
  // AND IT WALKS THE GAP BEFORE A TICK, NOT AFTER. av[] is computed
  // from the NEXT phase (p0 = ph + inc), so between tick k-1 and tick k
  // it holds exactly the contributions of the sample tick k is about to
  // emit -- stable, because ph only moves on a tick. Walking after the
  // tick instead would accumulate the following sample and put the
  // whole frame one sample out. Nothing needs latching either way.
  //
  // IN THE CROSS THE TICKS ARE BACK TO BACK, which is the same problem
  // the event list already has and takes the same answer: `busy` is
  // held while the walk runs and the harness waits the engine out. On
  // glass nothing waits, because the gap was always there.
  (* ramstyle = "MLAB" *) reg [23:0] amem [0:2*AU_CHANNELS-1];
  reg         abank;              // the half this frame is filling
  reg  [4:0]  wi;                 // 0..AU_CHANNELS; AU_CHANNELS is done
  reg         afresh;             // ...and whether this is a new frame
  wire        walking = (wi < AU_CHANNELS[4:0]);
  // the readback takes the port whenever it asks and the walk simply
  // waits, which costs nothing: av[] does not move between ticks, and
  // seventeen clocks of the ~900 available is not a shortage
  // ...and it waits for the wave tables' round (below): the samples it
  // adds up are the ones that round is fetching
  wire        aw_go = walking && !aud_rd && !ev_due && !rounding;
  wire [4:0]  ar_a  = aud_rd ? {~abank, aud_a} : {abank, wi[3:0]};
  wire signed [15:0] asel = avm[wi[3:0]];
  wire [15:0] amag = asel[15] ? (~asel + 16'd1) : asel;
  reg  [23:0] aq;
  reg  [4:0]  aw_a;
  reg         aw_e, afresh_r;
  reg  [15:0] amag_r;
  wire [24:0] asum = {1'b0, aq} + {9'd0, amag_r};
  // a whole frame peaks at 800 * 15,360 = 12,288,000 and the word holds
  // 16,777,215, so the saturate is a guard and not a behaviour
  wire [23:0] anew = afresh_r ? {8'd0, amag_r}
                   : asum[24] ? 24'hFFFFFF : asum[23:0];
  always @(posedge clk) begin
    aq       <= amem[ar_a];
    aw_a     <= {abank, wi[3:0]};
    amag_r   <= amag;
    aw_e     <= rst_n && aw_go;
    afresh_r <= afresh;
    if (rst_n && aw_e) amem[aw_a] <= anew;
    if (!rst_n) begin
      wi <= AU_CHANNELS[4:0]; abank <= 1'b0; afresh <= 1'b1;
    end else begin
      if (aw_go) wi <= wi + 5'd1;
      if (frame_go) begin
        afresh <= 1'b1; wi <= 5'd0;
      end else if (afresh && (reg_we || wav_we)) begin
        // FRAME_GO IS NOT THE END OF SETUP. It fires at I_GK, and the
        // frame's audio registers and wave pages are loaded well after
        // it -- so the walk it starts reads the PREVIOUS frame's vol
        // and the previous frame's tables. Measured: voices the law
        // called silent came back with thousands, because they had been
        // loud last frame and had not been zeroed yet.
        //
        // Rather than hunt for the exact clock setup ends, every walk
        // before the frame's FIRST TICK overwrites instead of adding
        // (afresh), which makes them idempotent -- so the walk is
        // simply started again each time anything under it moves, and
        // whichever one runs last is the one that counts.
        wi <= 5'd0;
      end else if (tick && !ev_due) begin
        // THE NEXT SAMPLE'S WALK -- but there is no next sample after
        // the frame's last tick, and starting one there put an 801st
        // set of contributions into a bank already finished. Measured
        // before the guard: choir's voice 0 read 5,616,208 against the
        // law's 5,608,928, one sample of a voice near full scale.
        if (ev_s != SAMPLES_PER_FRAME[9:0] - 10'd1) wi <= 5'd0;
        // the first tick's sample is already banked by the walk that
        // preceded it, so from here on the walks ADD
        if (ev_s == 10'd0) afresh <= 1'b0;
        // ---- AND THE BANK TURNS HERE, NOT AT frame_go ----------------
        // The frame's audio ENDS at its last sample; frame_go is much
        // later -- the top writes the pick, the pixel counts and these
        // counts, loads the audio registers and runs the whole VM
        // before it kicks the GPU. Flipping there meant the readback
        // read the bank before last, so the cart saw a frame that was
        // TWO old while the law's was one, and heard.zol's bars stood
        // a frame behind the sound: 6,555 pixels, and the totals
        // themselves matched perfectly the whole time.
        //
        // Turning it on the last sample also makes the stray ticks
        // between here and frame_go harmless: they land in the new
        // bank with afresh still set, so each simply overwrites, and
        // the walk that runs after the frame's registers are loaded
        // overwrites them all.
        if (ev_s == SAMPLES_PER_FRAME[9:0] - 10'd1) begin
          abank <= ~abank; afresh <= 1'b1;
        end
      end
    end
  end
  assign aud_q = aq;

  // the walk holds the harness the same way a pending event does
  assign busy = ev_due || walking || rounding || pend;
  reg        wmode [0:AU_CHANNELS-1];   // ctrl bit 6 (channels 0..3 only:
                                        // 4..15 are voices unconditionally)
  (* ramstyle = "M10K" *) reg [31:0] wmem [0:AU_CHANNELS * WAV_WORDS - 1];
  reg [8:0] rp, wp;
  reg pcm_have;
  wire wave_write = wav_we && !wav_ch[3];
  assign pcm_ready = rst_n && !wave_write && pcm_fill < 10'd512;
  wire push = pcm_valid && pcm_ready;
  wire want = tick && !ev_due && !frame_go && pcm_play;
  wire pop = want && pcm_fill != 0;
  wire [9:0] wa58 = push ? {1'b1,wp} : {wav_ch,wav_a};
  always @(posedge clk) begin
    if (push || wave_write) wmem[wa58] <= push ? pcm_data : wav_d;
    if (!rst_n) begin
      rp<=0; wp<=0; pcm_fill<=0; pcm_have<=0; pcm_starved<=0;
    end else begin
      pcm_have<=pop;
      if (want && !pop) pcm_starved<=1;
      if (pop) rp<=rp+1'b1;
      if (push) wp<=wp+1'b1;
      if (push != pop) pcm_fill<=push ? pcm_fill+1'b1 : pcm_fill-1'b1;
    end
  end

  function [2:0] duty_th(input [1:0] d);
    duty_th = (d == 2'd0) ? 3'd1 : (d == 2'd1) ? 3'd2 :
              (d == 2'd2) ? 3'd4 : 3'd6;
  endfunction
  // SHIFT-AND-ADD, NOT A MULTIPLIER (the DSPs are 66/66): vol is four bits,
  // so the product is four conditional adds -- sized to the RESULT
  function signed [15:0] vmul(input signed [7:0] s, input [3:0] v);
    begin
      vmul = (v[0] ? {{8{s[7]}}, s}       : 16'sd0)
           + (v[1] ? {{7{s[7]}}, s, 1'b0} : 16'sd0)
           + (v[2] ? {{6{s[7]}}, s, 2'b0} : 16'sd0)
           + (v[3] ? {{5{s[7]}}, s, 3'b0} : 16'sd0);
    end
  endfunction

  // ---- THE ROUND ----------------------------------------------------------
  // Started by anything under it -- a tick, an event, a register or page
  // load, the cold start, a new frame -- and seventeen steps long:
  //   A (ri = v):  v's phase (or, the round a tick starts, the next phase it
  //                just played -- which becomes its phase), plus its step: the
  //                next sample's phase, kept; its page's word asked
  //   B (v a step later): the word in hand, v's contribution -- pulse,
  //                triangle, noise or page, times its volume -- kept, and
  //                summed
  // A tick's round (adv) is never cut short: what asks meanwhile waits for
  // it (pend). The sample a tick plays is the sum of the round before it.
  reg  [4:0]  ri = 5'd17;            // 0..15 the step A's voice; 16 the last B; 17 done
  localparam [4:0] R_DONE = 5'd17;
  reg         adv, pend;
  reg         vb;                    // a B this clock
  reg  [3:0]  rv;                    // B's voice
  reg  [1:0]  rb;                    // ...the byte of its word
  reg  [23:0] pnr;                   // ...its next phase
  reg         c3;                    // the noise voice's carry, this round
  reg  signed [21:0] acc, total;     // the round's sum; the last whole one
  reg  [31:0] wq;
  wire        rounding = (ri != R_DONE);
  wire [3:0]  va = ri[3:0];
  wire [23:0] base = adv ? pnm[va] : (coldv[va] ? 24'd0 : phm[va]);
  wire [24:0] pa = {1'b0, base} + {1'b0, incm[va]};
  wire        stepA = rounding && !ri[4];
  // Tick starts the next voice round. Use the otherwise idle read first.
  wire [9:0] ra58 = pop ? {1'b1,rp} : {va,pa[23:18]};
  always @(posedge clk) if (pop || stepA) wq <= wmem[ra58];
  wire        trig = frame_go || reg_we || wav_we || phase_rst || ev_due;
  wire [7:0]  wbyte = (rb == 2'd0) ? wq[7:0]   : (rb == 2'd1) ? wq[15:8] :
                      (rb == 2'd2) ? wq[23:16] : wq[31:24];
  // B's contribution, for voice rv (spec order: advance, THEN synthesize from the new phase)
  wire [14:0] lnext = c3 ? {lfsr[0] ^ lfsr[1], lfsr[14:1]} : lfsr;
  wire [3:0]  bv = vol[rv];
  wire signed [15:0] bwm = vmul($signed(wbyte), bv);
  wire [7:0]  trw = pnr[23] ? ~pnr[22:15] : pnr[22:15];
  wire signed [8:0] trc = {1'b0, trw} - 9'sd128;
  wire signed [15:0] bpos = {2'd0, bv, 10'd0};
  wire signed [15:0] bav =
      rv[3] ? 16'sd0 : wmode[rv] ? (bwm <<< 3) :
      (rv == 4'd0 || rv == 4'd1) ? ((pnr[23:21] < duty_th(duty[rv[0]])) ? bpos : -bpos) :
      (rv == 4'd2) ? (vmul($signed(trc[7:0]), bv) <<< 3) :
      (rv == 4'd3) ? (lnext[0] ? bpos : -bpos) :
                     (bwm <<< 3);
  always @(posedge clk) begin
    vb <= 1'b0;
    if (stepA) begin

      pnm[va] <= pa[23:0];
      if (adv) begin phm[va] <= base; end
      rv <= va; rb <= pa[17:16]; pnr <= pa[23:0]; vb <= 1'b1;
      if (va == 4'd3) c3 <= pa[24];
    end
    if (vb) begin
      avm[rv] <= bav;
      acc <= ((rv == 4'd0) ? 22'sd0 : acc) + {{6{bav[15]}}, bav};
      if (rv == AU_CHANNELS[3:0] - 4'd1) total <= ((rv == 4'd0) ? 22'sd0 : acc) + {{6{bav[15]}}, bav};
    end
  end

  // ---- THE MIX: the last whole round's sum, >> 2, clamped (spec.AU_CLAMP) -
  reg tick_d;
`ifdef F38_STEREO
  // Fixed hard routing per dedicated build. Voice 0 occupies bits 1:0.
`ifdef F38_ROUTES
  localparam [31:0] ROUTES = `F38_ROUTES;
`else
  localparam [31:0] ROUTES = 32'd0;
`endif
  wire [1:0] route = ROUTES[{rv,1'b0} +: 2];
  reg signed [21:0] al, ar, tl, tr;
  wire signed [21:0] voice = {{6{bav[15]}},bav};
  wire signed [21:0] nl = (rv==0 ? 22'sd0 : al) + (route[1] ? 22'sd0 : voice);
  wire signed [21:0] nr = (rv==0 ? 22'sd0 : ar) + (route[0] ? 22'sd0 : voice);
  function signed [15:0] sat;
    input signed [21:0] x;
    begin sat = x > 22'sd131071 ? 16'sh7fff :
                x < -22'sd131072 ? 16'sh8000 : x[17:2]; end
  endfunction
  always @(posedge clk) begin
    if (!rst_n) begin left<=0; right<=0; tl<=0; tr<=0; al<=0; ar<=0; end
    else begin
      if (vb) begin
        al<=nl; ar<=nr;
        if (rv==4'd15) begin tl<=nl; tr<=nr; end
      end
      if (tick_d) begin
        left<=sat(tl + (pcm_have ? $signed({{4{wq[15]}},wq[15:0],2'b0}) : 22'sd0));
        right<=sat(tr + (pcm_have ? $signed({{4{wq[31]}},wq[31:16],2'b0}) : 22'sd0));
      end
    end
  end
`endif
  wire signed [19:0] mix_s = total[21:2];
  wire signed [15:0] mix_c =
      (mix_s < -20'sd32768) ? -16'sd32768 :
      (mix_s >  20'sd32767) ?  16'sd32767 : mix_s[15:0];

  integer i;
  always @(posedge clk) begin
    if (!rst_n) begin
      for (i = 0; i < AU_CHANNELS; i = i + 1) begin
        vol[i] <= 0; wmode[i] <= 1'b0;
      end
      coldv <= {AU_CHANNELS{1'b1}};    // (power-on: every phase zero, as the law's)
      duty[0] <= 0; duty[1] <= 0;
      lfsr <= 15'd1;
      sample <= 0;
      tick_d <= 1'b0;
      ri <= R_DONE; adv <= 1'b0; pend <= 1'b1;
    end else begin
      tick_d <= 1'b0;
      if (tick_d) sample <= mix_c;
      // the step: from a register load, or an event; the volume and its kin
      if (reg_we) begin
        if (reg_idx[0]) begin
          vol[reg_idx[4:1]] <= reg_data[3:0];
          wmode[reg_idx[4:1]] <= reg_data[6];
          if (reg_idx[4:1] < 4'd2) duty[reg_idx[1]] <= reg_data[5:4];
        end else
          incm[reg_idx[4:1]] <= reg_data[23:0];
      end
      if (phase_rst) begin                    // spec.AU_RESET
        coldv <= {AU_CHANNELS{1'b1}};
        lfsr <= 15'd1;
      end
      if (stepA && adv) coldv[va] <= 1'b0;    // (a phase written: no longer cold)
      if (frame_go) begin ev_p <= 7'd0; ev_s <= 10'd0; end
      else if (ev_due) begin
        ev_p <= ev_p + 7'd1;
        if (ev_ctl) begin
          vol[ev_ch] <= ev_w1[3:0];
          wmode[ev_ch] <= ev_w1[6];
          if (ev_ch < 4'd2) duty[ev_ch[0]] <= ev_w1[5:4];
        end else
          incm[ev_ch] <= ev_w1[23:0];
      end else if (tick) begin
        ev_s <= ev_s + 10'd1;
        lfsr <= lnext;                        // (the noise steps with the sample it played)
        tick_d <= 1'b1;
      end
      if (ev_we && ev_a == 2 * AU_EV_MAX) ev_p <= 7'd0;
      // the round's own clock
      if (tick && !ev_due && !phase_rst) begin ri <= 5'd0; adv <= 1'b1; pend <= 1'b0; end
      else if (trig) begin
        if (rounding && adv) begin pend <= 1'b1; ri <= ri + 5'd1; end   // (an advancing round is never cut, nor stalled)
        else begin ri <= 5'd0; adv <= 1'b0; end
      end else if (rounding) ri <= ri + 5'd1;
      else if (pend) begin ri <= 5'd0; adv <= 1'b0; pend <= 1'b0; end
    end
  end

endmodule
`default_nettype wire
