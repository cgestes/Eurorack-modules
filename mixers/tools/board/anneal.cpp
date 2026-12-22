// Simulated annealing for place.py. Reads a problem on stdin, writes "part x y angle side" lines.
// A cell is one part, or the same part in every copy of a repeated channel. Copies move together.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <map>
#include <random>
#include <string>
#include <vector>
using namespace std;
struct Pad { double x, y; int net; };
struct Part { string name; double box[4]; vector<pair<double,double>> pads; double x, y; int a, side, cell, fixedp; double dy; bool big = false;
              double r[4]; vector<pair<double,double>> pos; vector<int> nets; };
struct Obs { double r[4]; int sides; };
static vector<pair<double,double>> W;   // walls: x of a pin row and the cost of a net that crosses it
struct Net { double w; vector<pair<int,int>> pins; double cost; };
struct Stripe { int part, pad; double w; vector<array<double, 4>> boxes; };   // a pin that should be over one of these boxes
struct Cell { vector<int> parts; double small; };
static vector<Part> P; static vector<Obs> O; static vector<Net> N; static vector<Stripe> S; static vector<Cell> C;
static vector<vector<int>> stripesOf; static vector<vector<pair<int,double>>> mates;   // mates: parts that belong on the same side, and the cost if they are not
// through: cost per mm2 of parts back to back, which leaves no room for vias
static double L, T, R, B, margin, backCost, through; static int backs; static double firm = 1;   // extra weight while chips settle between obstacles and each other
static void turn(double x, double y, int a, int side, double &X, double &Y) {
  if (side) x = -x;                       // flip left to right, then turn as KiCad does (y points down)
  switch (a & 3) { case 0: X = x; Y = y; break; case 1: X = y; Y = -x; break; case 2: X = -x; Y = -y; break; default: X = -y; Y = x; }
}
static void refresh(Part &p) {
  double X, Y, U, V; turn(p.box[0], p.box[1], p.a, p.side, X, Y); turn(p.box[2], p.box[3], p.a, p.side, U, V);
  p.r[0] = p.x + min(X, U) - margin; p.r[2] = p.x + max(X, U) + margin; p.r[1] = p.y + min(Y, V) - margin; p.r[3] = p.y + max(Y, V) + margin;
  for (size_t i = 0; i < p.pads.size(); i++) { turn(p.pads[i].first, p.pads[i].second, p.a, p.side, X, Y); p.pos[i] = {p.x + X, p.y + Y}; }
}
// Spatial index: 4 mm bins per side, so an overlap test only sees the neighbours.
static const int GX = 16, GY = 32; static vector<int> bin[2][GX * GY], still[2][GX * GY]; static vector<int> stamp; static int stampNow = 0;
static void span(const double *r, int *b) { b[0] = clamp((int)((r[0] + 4) / 4), 0, GX - 1); b[1] = clamp((int)((r[1] + 1) / 4), 0, GY - 1);
  b[2] = clamp((int)((r[2] + 4) / 4), 0, GX - 1); b[3] = clamp((int)((r[3] + 1) / 4), 0, GY - 1); }
static void file(int i, bool in) { Part &p = P[i]; int b[4]; span(p.r, b);
  for (int y = b[1]; y <= b[3]; y++) for (int x = b[0]; x <= b[2]; x++) { auto &v = bin[p.side][y * GX + x];
    if (in) v.push_back(i); else { auto k = find(v.begin(), v.end(), i); *k = v.back(); v.pop_back(); } } }
// Density: parts may fill each 5 mm square of a side up to FILL of the room that the fixed parts leave. More costs CROWD per mm2.
static const int DX5 = 11, DY5 = 24; static double used[2][DX5 * DY5], room[2][DX5 * DY5], FILL = .7, CROWD = 0, crowd = 0;
static void cover5(const double *r, double (*f)[DX5 * DY5], int side, double sign, bool count) {
  int x0 = clamp((int)(r[0] / 5), 0, DX5 - 1), x1 = clamp((int)(r[2] / 5), 0, DX5 - 1), y0 = clamp((int)(r[1] / 5), 0, DY5 - 1), y1 = clamp((int)(r[3] / 5), 0, DY5 - 1);
  for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { double w = min(r[2], x * 5. + 5) - max(r[0], x * 5.), h = min(r[3], y * 5. + 5) - max(r[1], y * 5.); if (w <= 0 || h <= 0) continue;
    double &u = f[side][y * DX5 + x], c = FILL * room[side][y * DX5 + x]; if (count) crowd -= max(0., u - c); u += sign * w * h; if (count) crowd += max(0., u - c); } }
static inline double lap(const double *a, const double *b) {
  double w = min(a[2], b[2]) - max(a[0], b[0]); if (w <= 0) return 0;
  double h = min(a[3], b[3]) - max(a[1], b[1]); if (h <= 0) return 0;
  return w * h + .35 * min(w, h);
}
static double overlapPart(int i, const vector<char> &skip) {   // against everything except cells being moved
  const Part &p = P[i]; double s = 0;
  double m = margin, e[4] = {L, T, R, B};
  s += 6 * (max(0., e[0] - p.r[0] - m) + max(0., e[1] - p.r[1] - m) + max(0., p.r[2] - m - e[2]) + max(0., p.r[3] - m - e[3]));
  int b[4], base = (int)P.size(); span(p.r, b); stampNow++; stamp[i] = stampNow;
  for (int y = b[1]; y <= b[3]; y++) for (int x = b[0]; x <= b[2]; x++) {
    for (int j : bin[p.side][y * GX + x]) if (stamp[j] != stampNow) { stamp[j] = stampNow; if (!skip[j]) s += lap(p.r, P[j].r) * (p.big && P[j].big ? firm : 1); }
    for (int j : still[p.side][y * GX + x]) if (stamp[base + j] != stampNow) { stamp[base + j] = stampNow; s += lap(p.r, O[j].r) * (p.big ? firm : 1); } }
  return s;
}
static double behind(int i) {                                 // area shared with parts on the other side
  if (!through) return 0; const Part &p = P[i]; double s = 0; int b[4]; span(p.r, b); stampNow++;
  for (int y = b[1]; y <= b[3]; y++) for (int x = b[0]; x <= b[2]; x++) for (int j : bin[!p.side][y * GX + x]) if (stamp[j] != stampNow) {
    stamp[j] = stampNow; const double *a = p.r, *c = P[j].r; double w = min(a[2], c[2]) - max(a[0], c[0]), h = min(a[3], c[3]) - max(a[1], c[1]); if (w > 0 && h > 0) s += w * h; }
  return s * through;
}
static double netCost(const Net &n) {
  double a = 1e9, b = 1e9, c = -1e9, d = -1e9;
  for (auto &q : n.pins) { auto &z = P[q.first].pos[q.second]; a = min(a, z.first); c = max(c, z.first); b = min(b, z.second); d = max(d, z.second); }
  double e = 0; for (auto &w : W) if (a < w.first - .6 && c > w.first + .6) e += w.second;
  double len = c - a + d - b; if (n.w > 15) e += 12 * max(0., len - 2.6);      // a bypass capacitor belongs beside its pin
  return n.w * len + e;
}
static double own(int i) {
  const Part &p = P[i]; double s = p.side ? backCost * (p.box[2] - p.box[0]) * (p.box[3] - p.box[1]) : 0;
  for (auto &m : mates[i]) if (P[m.first].side != p.side) s += m.second;
  for (int k : stripesOf[i]) { auto [x, y] = p.pos[S[k].pad]; double e = 1e9; for (auto &q : S[k].boxes) e = min(e, max({0., q[0] - x, x - q[2]}) + max({0., q[1] - y, y - q[3]})); s += S[k].w * e; }
  return s;
}
int main(int argc, char **argv) {
  mt19937_64 g(atoi(argv[1])); double seconds = atof(argv[2]);
  int np, no, nn, ns; string w;
  cin >> L >> T >> R >> B >> margin >> backs >> backCost >> through >> np >> no >> nn >> ns; int nw; cin >> nw; W.resize(nw); for (auto &w : W) cin >> w.first >> w.second;
  P.resize(np); int nc = 0;
  for (auto &p : P) { int k; cin >> p.name; for (double &v : p.box) cin >> v; cin >> p.x >> p.y >> p.a >> p.side >> p.cell >> p.fixedp >> p.dy >> k;
    p.pads.resize(k); p.pos.resize(k); for (auto &q : p.pads) cin >> q.first >> q.second; nc = max(nc, p.cell + 1); refresh(p); }
  O.resize(no); for (auto &o : O) { for (double &v : o.r) cin >> v; cin >> o.sides; }
  N.resize(nn); for (int i = 0; i < nn; i++) { int k; cin >> N[i].w >> k; N[i].pins.resize(k); for (auto &q : N[i].pins) { cin >> q.first >> q.second; auto &v = P[q.first].nets; if (find(v.begin(), v.end(), i) == v.end()) v.push_back(i); } }
  S.resize(ns); stripesOf.resize(np); for (int i = 0; i < ns; i++) { int k; cin >> S[i].part >> S[i].pad >> S[i].w >> k; S[i].boxes.resize(k); for (auto &q : S[i].boxes) for (double &v : q) cin >> v; stripesOf[S[i].part].push_back(i); }
  int nm; cin >> nm; mates.resize(np); while (nm--) { int a, b; double v; cin >> a >> b >> v; mates[a].push_back({b, v}); mates[b].push_back({a, v}); }
  C.resize(nc); for (int i = 0; i < np; i++) if (!P[i].fixedp) C[P[i].cell].parts.push_back(i);
  stamp.assign(np + no, 0); for (int i = 0; i < np; i++) if (!P[i].fixedp) file(i, true);
  for (int i = 0; i < no; i++) { int b[4]; span(O[i].r, b); for (int k = 0; k < 2; k++) if (O[i].sides >> k & 1) for (int y = b[1]; y <= b[3]; y++) for (int x = b[0]; x <= b[2]; x++) still[k][y * GX + x].push_back(i); }
  CROWD = 6; FILL = .62;
  for (int k = 0; k < 2; k++) for (int y = 0; y < DY5; y++) for (int x = 0; x < DX5; x++) room[k][y * DX5 + x] = max(0., min(R, x * 5. + 5) - max(L, x * 5.)) * max(0., min(B, y * 5. + 5) - max(T, y * 5.));
  for (auto &o : O) for (int k = 0; k < 2; k++) if (o.sides >> k & 1) cover5(o.r, room, k, -1, false);
  for (int k = 0; k < 2; k++) for (double &v : room[k]) v = max(0., v);
  for (int i = 0; i < np; i++) if (!P[i].fixedp) cover5(P[i].r, used, P[i].side, 1, true);
  auto U = [&] { return uniform_real_distribution<double>(0, 1)(g); };
  vector<int> live; for (int i = 0; i < nc; i++) if (C[i].parts.size()) live.push_back(i);
  vector<int> big; for (int c : live) { Part &p = P[C[c].parts[0]]; if ((p.box[2] - p.box[0]) * (p.box[3] - p.box[1]) > 20) { big.push_back(c); for (int i : C[c].parts) P[i].big = true; } }
  bool warm = argc > 3;
  // A block is a chip with the small parts that are wired to it. Blocks can move or trade places as a whole.
  vector<int> hub(np, -1); vector<vector<int>> block(np); vector<int> chips;
  for (int i = 0; i < np; i++) if (!P[i].fixedp && P[i].name[0] == 'U') { hub[i] = i; chips.push_back(i); }
  for (int round = 0; round < 4; round++) { vector<int> next = hub; for (int i = 0; i < np; i++) if (!P[i].fixedp && hub[i] < 0) { map<int, double> pull;
      for (int n : P[i].nets) if (N[n].pins.size() < 12) for (auto &q : N[n].pins) if (hub[q.first] >= 0) pull[hub[q.first]] += N[n].w / N[n].pins.size();
      double top = 0; for (auto &k : pull) if (k.second > top) { top = k.second; next[i] = k.first; } } hub = next; }
  for (int i = 0; i < np; i++) if (hub[i] >= 0) block[hub[i]].push_back(P[i].cell);
  auto setCell = [&](int c, double x, double y, int a, int side) { for (int i : C[c].parts) { Part &p = P[i]; file(i, false); if (CROWD) cover5(p.r, used, p.side, -1, true); p.x = x; p.y = y + p.dy; p.a = a; p.side = side; refresh(p); file(i, true); if (CROWD) cover5(p.r, used, p.side, 1, true); } };
  auto snap = [](double v) { return round(v * 10) / 10; };
  if (!warm) for (int c : live) { double span = P[C[c].parts.back()].dy; setCell(c, snap(L + 3 + U() * (R - L - 6)), snap(T + 3 + U() * max(1., B - T - 6 - span)), g() & 3, backs ? g() & 1 : (int)P[C[c].parts[0]].side); }
  for (auto &n : N) n.cost = netCost(n);
  vector<char> skip(np, 0); vector<int> touched; vector<char> mark(nn, 0);
  double lambda = 1, temp = 1; long blocks = 0;
  auto part = [&](const vector<int> &cells) {   // overlap and own cost of all parts in these cells, pairs between them counted once
    double s = 0; vector<int> all; for (int c : cells) for (int i : C[c].parts) all.push_back(i);
    for (int i : all) skip[i] = 1;
    double o = 0; for (int i : all) { o += overlapPart(i, skip); s += own(i) + behind(i); }
    for (size_t a = 0; a < all.size(); a++) for (size_t b = a + 1; b < all.size(); b++) if (P[all[a]].side == P[all[b]].side) o += lap(P[all[a]].r, P[all[b]].r) * (P[all[a]].big && P[all[b]].big ? firm : 1);
    for (int i : all) skip[i] = 0;
    return s + lambda * o + CROWD * crowd; };
  auto clock0 = chrono::steady_clock::now(); long it = 0; double f = 0;
  double T0 = warm ? atof(argv[3]) : 25, T1 = .02, L0 = warm ? 15 : 1.5, L1 = 500;   // the third argument: how much a placement may be shaken up again
  while (true) {
    if (it++ % 256 == 0) { f = chrono::duration<double>(chrono::steady_clock::now() - clock0).count() / seconds; if (f >= 1) break;
      temp = T0 * pow(T1 / T0, f); lambda = L0 * pow(L1 / L0, min(1., f * 1.1)); firm = max(1., 25 / lambda); }
    if (it % 40 == 0 && chips.size() > 1) {
      int u = chips[g() % chips.size()], v = -1; vector<int> cells; vector<array<double, 3>> old; double reach = 2 + U() * 9, dx, dy, ex = 0, ey = 0;
      auto near = [&](int c) { for (int k : block[c]) { Part &q = P[C[k].parts[0]]; if (hypot(q.x - P[c].x, q.y - P[c].y) < reach && q.side == P[c].side) cells.push_back(k); } };
      near(u); size_t split = cells.size();
      if (U() < .3) { v = chips[g() % chips.size()]; if (v == u || P[v].side != P[u].side) continue; near(v); dx = P[v].x - P[u].x; dy = P[v].y - P[u].y; ex = -dx; ey = -dy; }
      else { double range = max(.3, 40 * pow(1 - f, 2)) * (warm ? .2 : 1); dx = snap((U() * 2 - 1) * range); dy = snap((U() * 2 - 1) * range); }
      touched.clear(); for (int c : cells) for (int i : C[c].parts) for (int n : P[i].nets) if (!mark[n]) { mark[n] = 1; touched.push_back(n); }
      double before = part(cells); for (int n : touched) before += N[n].cost;
      for (size_t k = 0; k < cells.size(); k++) { Part &q = P[C[cells[k]].parts[0]]; old.push_back({q.x, q.y - q.dy, 0}); setCell(cells[k], snap(q.x + (k < split ? dx : ex)), snap(q.y - q.dy + (k < split ? dy : ey)), q.a, q.side); }
      double after = part(cells); vector<double> fresh(touched.size()); for (size_t i = 0; i < touched.size(); i++) after += fresh[i] = netCost(N[touched[i]]);
      if (after <= before || U() < exp((before - after) / (temp * 2))) { for (size_t i = 0; i < touched.size(); i++) N[touched[i]].cost = fresh[i]; blocks++; }
      else for (size_t k = 0; k < cells.size(); k++) { Part &q = P[C[cells[k]].parts[0]]; setCell(cells[k], old[k][0], old[k][1], q.a, q.side); }
      for (int n : touched) mark[n] = 0; continue; }
    vector<int> cells{(it & 7) == 0 && big.size() ? big[g() % big.size()] : live[g() % live.size()]}; Part &p = P[C[cells[0]].parts[0]];
    double ox = p.x, oy = p.y - p.dy; int oa = p.a, os = p.side; double x = ox, y = oy; int a = oa, side = os; int d = -1; double dx = 0, dy = 0; int da = 0, ds = 0;
    double m = U(), range = max(.15, 45 * pow(1 - f, 2.2)) * (warm ? .15 : 1);
    if (m < .62) { x = snap(ox + (U() * 2 - 1) * range); y = snap(oy + (U() * 2 - 1) * range); if (U() < .2) a = g() & 3; }
    else if (m < .78) a = (oa + 1 + g() % 3) & 3;
    else if (m < .84 && backs) { side = !os; if (U() < .5) { x = snap(ox + (U() * 2 - 1) * range); y = snap(oy + (U() * 2 - 1) * range); } }
    else { d = live[g() % live.size()]; if (d == cells[0] || C[d].parts.size() != C[cells[0]].parts.size()) continue; Part &q = P[C[d].parts[0]];
      if (!backs && q.side != p.side) continue;
      cells.push_back(d); dx = q.x; dy = q.y - q.dy; da = q.a; ds = q.side; }
    touched.clear(); for (int c : cells) for (int i : C[c].parts) for (int n : P[i].nets) if (!mark[n]) { mark[n] = 1; touched.push_back(n); }
    double before = part(cells); for (int n : touched) before += N[n].cost;
    if (d < 0) setCell(cells[0], x, y, a, side); else { setCell(cells[0], dx, dy, oa, ds); setCell(d, ox, oy, da, os); }
    double after = part(cells); vector<double> fresh(touched.size()); for (size_t i = 0; i < touched.size(); i++) after += fresh[i] = netCost(N[touched[i]]);
    if (after <= before || U() < exp((before - after) / temp)) { for (size_t i = 0; i < touched.size(); i++) N[touched[i]].cost = fresh[i]; }
    else { setCell(cells[0], ox, oy, oa, os); if (d >= 0) setCell(d, dx, dy, da, ds); }
    for (int n : touched) mark[n] = 0;
  }
  firm = 1; double wire = 0, over = 0, extra = 0; for (auto &n : N) wire += netCost(n);
  for (int i = 0; i < np; i++) if (!P[i].fixedp) { double o = overlapPart(i, skip); if (o > 1e-6) fprintf(stderr, "overlap %s %.3f\n", P[i].name.c_str(), o); over += o; extra += own(i) + behind(i) / 2; }
  fprintf(stderr, "score %.1f wire %.1f overlap %.4f other %.1f moves %ld blocks %ld crowd %.1f\n", wire + extra + 1000 * over, wire, over, extra, it, blocks, crowd);
  printf("%.3f %.4f\n", wire + extra + 1000 * over, over);
  for (auto &p : P) if (!p.fixedp) printf("%s %.4f %.4f %d %d\n", p.name.c_str(), p.x, p.y, p.a * 90, p.side);
}
