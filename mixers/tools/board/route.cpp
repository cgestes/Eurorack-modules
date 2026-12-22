// Negotiated-congestion router (PathFinder) on a 0.1 mm grid with two signal layers and inner planes.
// Every net may first cross others at a price. The price of contested cells rises until no net shares one.
// Reads the problem written by build.py on stdin, writes "T net layer x y X Y width" and "V net x y" lines.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <iostream>
#include <queue>
#include <random>
#include <string>
#include <vector>
using namespace std;
typedef pair<float, int> QE;
static int NX, NY, N; static double G, X0, Y0, CLR, VIA, DRILL, EDGE, HOLEPAD;
static const double EPS = .012;                  // covers the space between grid points
struct Pad { int net, mask, th, probe; double x, y, hx, hy, r; vector<int> cells; };
struct Region { double x, y, X, Y; };
struct Net { string name; int cls; bool plane; double stiff; int tone; double loud; vector<Region> regions; vector<vector<int>> groups; vector<int> clsOf, own;
             vector<array<int,2>> dummy; vector<int> path[2]; vector<vector<int>> seg; vector<int> segCls; vector<int> vias; int fails = 0; vector<int> rim; double still = 0; };   // rim: the edges of the pads of a quiet net. still: what they pick up from other pads
static vector<double> HW;                          // half widths, the last class is the via
static vector<Pad> P; static vector<Net> M;
struct Near { float d1, d2; int n1; };
static vector<Near> stat_[2]; static vector<float> anyPad; static vector<float> hist[3]; static vector<vector<uint16_t>> occ[2], still[2];   // still: only the nets that do not move in the present step
static inline int id(int x, int y) { return y * NX + x; }
static double padDist(const Pad &p, double x, double y) {   // 0 inside
  double a = fabs(x - p.x) - (p.hx - p.r), b = fabs(y - p.y) - (p.hy - p.r); double o = hypot(max(a, 0.), max(b, 0.)) + min(max(a, b), 0.);
  return o - p.r;
}
static inline double foreign(int l, int c, int net) { auto &s = stat_[l][c]; return s.n1 == net ? s.d2 : s.d1; }
static vector<int> discs[8][8]; static vector<pair<int,int>> discXY[8][8];
static int nc;                                     // classes including the via
static vector<int> mark; static int markNow = 0;
template <class F> static void cover(const Net &n, F f) {   // every (class, layer, cell) this net makes unusable for others, once
  for (int c = 0; c < nc; c++) for (int l = 0; l < 2; l++) {
    markNow++;
    auto put = [&](int cell, int k) { int x = cell % NX, y = cell / NX; for (auto &d : discXY[k][c]) { int u = x + d.first, v = y + d.second; if (u < 0 || v < 0 || u >= NX || v >= NY) continue; int q = id(u, v); if (mark[q] != markNow) { mark[q] = markNow; f(c, l, q); } } };
    for (size_t s = 0; s < n.seg.size(); s++) for (int q : n.seg[s]) if (q / N == l) put(q % N, n.segCls[s]);
    for (int v : n.vias) put(v, nc - 1);
  }
}
static void stamp(const Net &n, int d) { cover(n, [&](int c, int l, int q) { occ[l][c][q] += d; }); }
static inline bool viaStatic(int c, int net) { return anyPad[c] >= HOLEPAD + DRILL / 2 && foreign(0, c, net) >= VIA / 2 + CLR + EPS && foreign(1, c, net) >= VIA / 2 + CLR + EPS; }
// Crosstalk. tone 1: carries audio, 2: a quiet node that must not pick it up. aura[t-1] is how close tracks and pads of tone t are,
// about 1 beside a parallel track at the smallest spacing. It falls with the gap like the coupling between two tracks does.
// From 0.6 mm on, ground copper fits in between and halves it.
static vector<float> aura[2][2]; static vector<vector<pair<pair<int,int>, float>>> glow; static double SHY = 20, POLISH = 160; static const int FAR_ = 13;
static double coupling(double gap) { return gap > 1.2 ? 0 : gap >= .6 ? .05 * exp(-(gap - .6) / .5) : exp(-(max(gap, .15) - .15) / .19); }
// A quiet node on the rear needs ground on In2 behind it. over: what a track there picks up from a supply on In2, in the same measure as aura.
// Right behind it that is as much as 8 tracks at the smallest spacing. A via counts like 1.5 mm of track.
static vector<float> over; static const int OVERVIA = 15; static double SHYLEAST = 5;
static double behind(double gap) { return gap <= 0 ? 8 : gap > 1.1 ? 0 : max(8 * exp(-gap / .11), .22 * exp(-(gap - .4) / .47)); }
// Two vias side by side couple through the whole board, far more than their pads do. post: the same measure for a via, in cells of track.
// Below 1.1 mm from centre to centre no ground copper fits between them on the inner layers.
static vector<float> post[2]; static const int POST = 20;
static double barrel(double d) { return (d < 1.1 ? 5.9 * exp(-(max(d, .65) - .65) / .36) : .53 * exp(-(d - 1.2) / .32)) / G; }
static void shine(const Net &n, float d) { if (!n.tone) return; d *= n.loud;
  for (int c : n.vias) for (int y = -POST; y <= POST; y++) for (int x = -POST; x <= POST; x++) { int u = c % NX + x, v = c / NX + y; if (u >= 0 && v >= 0 && u < NX && v < NY) post[n.tone - 1][id(u, v)] += d * barrel(hypot(x, y) * G); }
  for (int c : n.vias) for (int y = -FAR_; y <= FAR_; y++) for (int x = -FAR_; x <= FAR_; x++) { int u = c % NX + x, v = c / NX + y; if (u >= 0 && v >= 0 && u < NX && v < NY) for (auto &a : aura[n.tone - 1]) a[id(u, v)] += d * coupling(hypot(x, y) * G - VIA / 2 - .1); }
  for (size_t i = 0; i < n.seg.size(); i++) for (int q : n.seg[i]) { int x = q % N % NX, y = q % N / NX; auto &a = aura[n.tone - 1][q / N];
  for (auto &g : glow[n.segCls[i]]) { int u = x + g.first.first, v = y + g.first.second; if (u >= 0 && v >= 0 && u < NX && v < NY) a[id(u, v)] += d * g.second; } } }
static double VIACOST = 14; static double pf = .5; static bool hard = false, walls = false, shy = false;   // hard: never cross another net. walls: never cross one that stays where it is. shy: keep away from what should not be heard
static vector<float> best; static vector<int> from; static vector<int> seen; static int seenNow = 0; static vector<uint8_t> tree; static vector<uint8_t> ownVia;
static bool edgeOK(int c, double h) { int x = c % NX, y = c / NX; double a = min(min(x, NX - 1 - x), min(y, NY - 1 - y)) * G; return a >= EDGE + h; }
static double octile(double a, double b) { a = fabs(a); b = fabs(b); return max(a, b) + .4142 * min(a, b); }
// Grow the net by one connection. Returns false when no way exists.
static bool connect(int ni, int cls, const vector<int> &src, const vector<uint8_t> &goal, double bx, double by, double BX, double BY, bool toPlane, double stiff, Net &n) {
  seenNow++; priority_queue<QE, vector<QE>, greater<QE>> q; double h = HW[cls];
  auto H = [&](int c) { double x = c % NX, y = c / NX; double a = max({bx - x, x - BX, 0.}), b = max({by - y, y - BY, 0.}); return 1.25 * (shy ? stiff : 1) * octile(a, b); };   // a little greedy, for speed
  auto relax = [&](int s, double g, int f) { if (seen[s] != seenNow || g < best[s] - 1e-4) { seen[s] = seenNow; best[s] = g; from[s] = f; q.push({(float)(g + H(s % N)), s}); } };
  for (int s : src) relax(s, 0, -1);
  static const int DX[8] = {1, -1, 0, 0, 1, 1, -1, -1}, DY[8] = {0, 0, 1, -1, 1, -1, 1, -1};
  int end = -1; bool viaEnd = false; double endCost = 1e18; int endAt = -1;
  auto inPlane = [&](int c) { double x = X0 + (c % NX) * G, y = Y0 + (c / NX) * G; for (auto &r : n.regions) if (x > r.x && x < r.X && y > r.y && y < r.Y) return true; return false; };
  auto viaPrice = [&](int c) { if (!viaStatic(c, ni) || !edgeOK(c, VIA / 2) || ownVia[c] == 1) return -1.;
    int o = max(occ[0][nc - 1][c], occ[1][nc - 1][c]); if (hard && o || walls && (still[0][nc - 1][c] || still[1][nc - 1][c])) return -1.; double near = shy && n.tone ? 5 * SHY * stiff * max(0.f, aura[2 - n.tone][0][c] + aura[2 - n.tone][1][c]) + SHY * stiff * max(0.f, post[2 - n.tone][c]) : 0;
    if (n.tone == 2) near += OVERVIA * max(SHY, SHYLEAST) * stiff * over[c];
    return VIACOST * (1 + hist[2][c]) * (1 + pf * o) + (o ? 4 * pf * o : 0) + VIACOST * (stiff - 1) * .5 + near; };
  while (!q.empty()) {
    auto [f, s] = q.top(); q.pop(); int l = s / N, c = s % N; double g = best[s];
    if (f > g + H(c) + 1e-3) continue; if (f >= endCost) break;
    if (goal[s]) { end = s; viaEnd = false; break; }
    if (toPlane && inPlane(c)) { double v = ownVia[c] == 2 ? 0 : viaPrice(c); if (v >= 0 && g + v < endCost) { endCost = g + v; endAt = s; } }
    int x = c % NX, y = c / NX; int pd = -1; if (from[s] >= 0 && from[s] / N == l) { int k = c - from[s] % N; for (int d = 0; d < 8; d++) if (k == DY[d] * NX + DX[d]) pd = d; }
    for (int d = 0; d < 8; d++) { int u = x + DX[d], v = y + DY[d]; if (u < 0 || v < 0 || u >= NX || v >= NY) continue; int t = id(u, v);
      if (foreign(l, t, ni) < h + CLR + EPS || !edgeOK(t, h)) continue; int o = occ[l][cls][t]; if (hard && o || walls && still[l][cls][t]) continue;
      double w = (d < 4 ? 1 : 1.4142) * ((1 + hist[l][t]) * (1 + pf * o) + stiff - 1) + (pd >= 0 && pd != d ? .25 : 0);
      if (n.tone == 2 && l == 1 && over[t]) w += (d < 4 ? 1 : 1.4142) * max(SHY, SHYLEAST) * stiff * over[t];
      if (shy && n.tone) w += (d < 4 ? 1 : 1.4142) * SHY * max(0.f, aura[2 - n.tone][l][t]) * stiff;
      relax(l * N + t, g + w, s); }
    double v = ownVia[c] == 2 ? 0 : viaPrice(c); int t = (1 - l) * N + c;
    if (v >= 0 && foreign(1 - l, c, ni) >= h + CLR + EPS) relax(t, g + v, s);
  }
  if (end < 0 && endAt >= 0) { end = endAt; viaEnd = true; }
  if (end < 0) return false;
  vector<int> cells; if (viaEnd && ownVia[end % N] != 2) n.vias.push_back(end % N);
  for (int s = end; s >= 0; s = from[s]) { cells.push_back(s); int f = from[s]; if (f >= 0 && f / N != s / N && ownVia[s % N] != 2) n.vias.push_back(s % N); }
  n.seg.push_back(cells); n.segCls.push_back(cls); return true;
}
static void markOwnVias(const Net &n, bool on) {   // 2: a via is here, 1: too near one of our own vias for another hole
  int R = (int)ceil((DRILL + .25 + EPS) / G);
  for (int pass = 0; pass < 2; pass++) for (int v : n.vias) { int x = v % NX, y = v / NX; if (pass || !on) { ownVia[v] = on ? 2 : 0; if (on) continue; }
    for (int b = -R; b <= R; b++) for (int a = -R; a <= R; a++) { int u = x + a, w = y + b; if (u < 0 || w < 0 || u >= NX || w >= NY || hypot(a, b) * G >= DRILL + .25 + EPS) continue; ownVia[id(u, w)] = on ? 1 : 0; } }
}
static bool routeNet(int ni) {
  Net &n = M[ni]; n.seg.clear(); n.segCls.clear(); n.vias.clear(); n.fails = 0;
  vector<int> joined;                               // cells of everything already tied to the plane
  static vector<uint8_t> goal; goal.resize(2 * N);
  for (size_t gi = 0; gi < n.groups.size(); gi++) {
    auto &grp = n.groups[gi]; int cls = n.clsOf[gi]; vector<int> src; vector<int> left(grp.begin() + 1, grp.end());
    auto padCells = [&](int p, vector<int> &out) { for (int c : P[p].cells) for (int l = 0; l < 2; l++) if (P[p].mask >> l & 1) out.push_back(l * N + c); };
    padCells(grp[0], src); bool th = P[grp[0]].th;
    size_t seg0 = n.seg.size();
    auto grow = [&](bool plane) {
      for (size_t s = max(seg0, (size_t)0); s < n.seg.size(); s++) if (s >= seg0) for (int c : n.seg[s]) src.push_back(c);
      seg0 = n.seg.size(); markOwnVias(n, true); };
    while (left.size()) {
      vector<int> set; double bx = 1e9, by = 1e9, BX = -1, BY = -1;
      bool parts = false; for (int p : left) parts |= !P[p].probe;             // test pads come last. They carry no current, so a thin track will do
      for (int p : left) if (!parts || !P[p].probe) { vector<int> t; padCells(p, t); for (int c : t) { goal[c] = 1; set.push_back(c); double x = c % N % NX, y = c % N / NX; bx = min(bx, x); BX = max(BX, x); by = min(by, y); BY = max(BY, y); } }
      bool ok = connect(ni, parts ? cls : min(cls, 1), src, goal, bx, by, BX, BY, false, n.stiff, n); for (int c : set) goal[c] = 0;
      if (!ok) { n.fails += left.size(); break; }
      int e = n.seg.back()[0]; size_t k = 0; for (; k < left.size(); k++) { vector<int> t; padCells(left[k], t); if (find(t.begin(), t.end(), e) != t.end()) break; }
      padCells(left[k], src); th |= P[left[k]].th; left.erase(left.begin() + k); grow(false);
    }
    if (n.plane && !(th && n.regions.size() && [&] { for (int p : grp) if (P[p].th) for (auto &r : n.regions) if (P[p].x > r.x && P[p].x < r.X && P[p].y > r.y && P[p].y < r.Y) return true; return false; }())) {
      double bx = 1e9, BX = -1, by = 0, BY = NY; for (auto &r : n.regions) { bx = min(bx, (r.x - X0) / G); BX = max(BX, (r.X - X0) / G); }
      vector<int> near; if (!n.own[gi]) near = joined; if (near.size()) { bx = 0; BX = NX; }
      for (int c : near) goal[c] = 1; bool ok = connect(ni, cls, src, goal, bx, by, BX, BY, true, n.own[gi] ? 5 : n.stiff, n); for (int c : near) goal[c] = 0;
      if (!ok) n.fails++; else grow(true);
    }
    if (n.plane) joined.insert(joined.end(), src.begin(), src.end());
  }
  markOwnVias(n, false); return n.fails == 0;
}
static int conflicts(const Net &n, bool raise, double amount) {   // cells of this net that another net also claims
  int k = 0; for (size_t s = 0; s < n.seg.size(); s++) for (int q : n.seg[s]) if (occ[q / N][n.segCls[s]][q % N] > 1) { k++; if (raise) hist[q / N][q % N] += amount; }
  for (int v : n.vias) if (max(occ[0][nc - 1][v], occ[1][nc - 1][v]) > 1) { k++; if (raise) hist[2][v] += amount; }
  return k;
}
static double wire() { double w = 0; for (auto &n : M) for (auto &s : n.seg) for (size_t i = 1; i < s.size(); i++) w += s[i] / N != s[i - 1] / N ? 0 : abs(s[i] - s[i - 1]) == 1 || abs(s[i] - s[i - 1]) == NX ? G : G * 1.4142; return w; }
int main(int argc, char **argv) {
  double seconds = atof(argv[1]); double CAP = argc > 3 ? atof(argv[3]) : 60, INC = argc > 4 ? atof(argv[4]) : .12; mt19937 rng(argc > 2 ? atoi(argv[2]) : 1); if (argc > 5) POLISH = atof(argv[5]);
  double W, Hh; int np, nn, k; cin >> X0 >> Y0 >> W >> Hh >> G >> CLR >> VIA >> DRILL >> EDGE >> HOLEPAD >> k; HW.resize(k); for (double &h : HW) cin >> h; HW.push_back(VIA / 2); nc = HW.size();
  double clear; int supplies; cin >> clear >> supplies; vector<Region> supply(supplies); for (auto &q : supply) cin >> q.x >> q.y >> q.X >> q.Y;
  NX = lround(W / G) + 1; NY = lround(Hh / G) + 1; N = NX * NY;
  cin >> nn; M.resize(nn); for (auto &n : M) { int r, g; cin >> n.name >> n.stiff >> n.plane >> n.tone >> n.loud >> r; n.regions.resize(r); for (auto &q : n.regions) cin >> q.x >> q.y >> q.X >> q.Y; cin >> g; n.groups.resize(g); n.clsOf.resize(g); for (int i = 0; i < g; i++) { int m; cin >> n.clsOf[i] >> m; n.own.push_back(n.clsOf[i] >= 10); n.clsOf[i] %= 10;   // own: this pad gets a via of its own close by, not a track to a neighbour's
      n.groups[i].resize(m); for (int &p : n.groups[i]) cin >> p; } }
  cin >> np; P.resize(np); for (auto &p : P) cin >> p.net >> p.mask >> p.th >> p.probe >> p.x >> p.y >> p.hx >> p.hy >> p.r;
  if (!cin) { fprintf(stderr, "bad input\n"); return 2; }
  for (int l = 0; l < 2; l++) { stat_[l].assign(N, {9, 9, -2}); occ[l].assign(nc, vector<uint16_t>(N, 0)); } for (auto &h : hist) h.assign(N, 0); anyPad.assign(N, 9); mark.assign(N, 0); over.assign(N, 0);
  for (int c = 0; c < N; c++) for (auto &q : supply) { double x = X0 + (c % NX) * G, y = Y0 + (c / NX) * G; over[c] = max(over[c], (float)behind(hypot(max({q.x - x, x - q.X, 0.}), max({q.y - y, y - q.Y, 0.})) - .1)); }
  best.resize(2 * N); from.resize(2 * N); seen.assign(2 * N, 0); ownVia.assign(N, 0);
  for (auto &p : P) { double R = 1.3; for (int y = max(0, (int)((p.y - p.hy - R - Y0) / G)); y <= min(NY - 1, (int)((p.y + p.hy + R - Y0) / G)); y++) for (int x = max(0, (int)((p.x - p.hx - R - X0) / G)); x <= min(NX - 1, (int)((p.x + p.hx + R - X0) / G)); x++) {
      double d = padDist(p, X0 + x * G, Y0 + y * G); int c = id(x, y); anyPad[c] = min(anyPad[c], (float)(p.th ? d - .03 : d));   // 0.45 mm from hole to hole at the stack pins
      if (d < -.04) p.cells.push_back(c);
      for (int l = 0; l < 2; l++) if (p.mask >> l & 1) { auto &s = stat_[l][c]; if (p.net == s.n1 && s.n1 >= 0) s.d1 = min(s.d1, (float)d); else if (d < s.d1) { s.d2 = s.d1; s.d1 = d; s.n1 = p.net; } else s.d2 = min(s.d2, (float)d); } } }
  for (int a = 0; a < nc; a++) for (int b = 0; b < nc; b++) { double r = HW[a] + HW[b] + CLR; int R = ceil((r + EPS) / G);
    // Straight up, down or sideways the distance between two grid points is exact, so there the bare minimum will do.
    for (int y = -R; y <= R; y++) for (int x = -R; x <= R; x++) if (hypot(x, y) * G < (x && y ? r + EPS : r - 1e-6)) discXY[a][b].push_back({x, y}); }
  vector<int> order(nn); for (int i = 0; i < nn; i++) order[i] = i;
  auto span = [&](int i) { double a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (auto &g : M[i].groups) for (int p : g) { a = min(a, P[p].x); c = max(c, P[p].x); b = min(b, P[p].y); d = max(d, P[p].y); } return M[i].plane ? 5. : c - a + d - b; };
  sort(order.begin(), order.end(), [&](int a, int b) { return span(a) < span(b); });
  auto el = [] { return clock() / (double)CLOCKS_PER_SEC; };   // the time this program worked, whatever else the computer does
  for (auto &t : aura) for (auto &a : t) a.assign(N, 0);
  for (auto &a : post) a.assign(N, 0);
  double line = 0; for (int y = -10; y <= 10; y++) line += coupling(hypot(.35, y * G) - .2);
  glow.resize(nc); for (int a = 0; a < nc; a++) for (int y = -FAR_; y <= FAR_; y++) for (int x = -FAR_; x <= FAR_; x++) if (double k = coupling(hypot(x, y) * G - .1 - HW[a])) glow[a].push_back({{x, y}, (float)(k / line)});
  for (auto &p : P) if (p.net >= 0 && M[p.net].tone) for (int y = max(0, (int)((p.y - p.hy - 1.3 - Y0) / G)); y <= min(NY - 1, (int)((p.y + p.hy + 1.3 - Y0) / G)); y++) for (int x = max(0, (int)((p.x - p.hx - 1.3 - X0) / G)); x <= min(NX - 1, (int)((p.x + p.hx + 1.3 - X0) / G)); x++)
    for (int l = 0; l < 2; l++) if (p.mask >> l & 1) aura[M[p.net].tone - 1][l][id(x, y)] += M[p.net].loud * coupling(padDist(p, X0 + x * G, Y0 + y * G) - .1);
  for (auto &p : P) if (p.th && p.net >= 0 && M[p.net].tone) for (int c = 0; c < N; c++) { double k = padDist(p, X0 + (c % NX) * G, Y0 + (c / NX) * G) + VIA / 2; if (k < POST * G) post[M[p.net].tone - 1][c] += M[p.net].loud * barrel(k); }
  for (auto &p : P) if (p.net >= 0 && M[p.net].tone == 2) for (int c : p.cells) for (int l = 0; l < 2; l++) if (p.mask >> l & 1) { int x = c % NX, y = c / NX;
    if (max(padDist(p, X0 + (x - 1) * G, Y0 + y * G), padDist(p, X0 + (x + 1) * G, Y0 + y * G)) >= -.04 || max(padDist(p, X0 + x * G, Y0 + (y - 1) * G), padDist(p, X0 + x * G, Y0 + (y + 1) * G)) >= -.04) { M[p.net].rim.push_back(l * N + c); M[p.net].still += aura[0][l][c]; } }
  // What a quiet net picks up, in mm of parallel track at the smallest spacing.
  auto hears = [&](const Net &n) { double s = -n.still; if (n.tone != 2) return 0.; for (int q : n.rim) s += aura[0][q / N][q % N]; for (auto &v : n.seg) for (int q : v) s += aura[0][q / N][q % N] + (q / N ? over[q % N] : 0); for (int v : n.vias) s += OVERVIA * over[v] + post[0][v]; return s * G; };
  // Nets keep their distance from the first round on. What is once routed side by side is hard to part again.
  // The wish fades from round to round, so that in the end every net finds its way.
  int it = 0, bad = 1, fails = 0;
  vector<int> todo = order; int stuck = 0; shy = true; SHY = 25; pf = .4;
  for (; el() < seconds; it++, SHY *= .98) {
    for (int i : todo) { stamp(M[i], -1); shine(M[i], -1); routeNet(i); stamp(M[i], 1); shine(M[i], 1); }
    vector<int> next; bad = fails = 0; for (int i : order) { int k = conflicts(M[i], true, INC); fails += M[i].fails; if (k || M[i].fails) next.push_back(i); bad += k; }
    fprintf(stderr, "round %d  %.0f s  %zu nets in conflict, %d cells, %d without a path, %.0f mm\n", it, el(), next.size(), bad, fails, wire());
    if (!bad && !fails) break; // Near the end, let the neighbours of a conflict move too. Otherwise they never give way.
    int reach = 15; if (next.size() < 14 && ++stuck % 24 == 0) { reach = 40; pf = 4; }   // still stuck: reopen a wider area at a low price
    if (next.size() < 14 && (it % 3 == 0 || reach > 15)) { vector<pair<int,int>> spot; for (int i : next) for (size_t s = 0; s < M[i].seg.size(); s++) for (int q : M[i].seg[s]) if (occ[q / N][M[i].segCls[s]][q % N] > 1) spot.push_back({q % N % NX, q % N / NX});
      vector<char> in(nn, 0); for (int i : next) in[i] = 1;
      for (int i : order) if (!in[i]) { for (auto &s : M[i].seg) { for (size_t k = 0; k < s.size() && !in[i]; k += 4) for (size_t j = 0; j < spot.size(); j += 3) if (abs(s[k] % N % NX - spot[j].first) < reach && abs(s[k] % N / NX - spot[j].second) < reach) { in[i] = 1; next.push_back(i); break; } if (in[i]) break; } } }
    shuffle(next.begin(), next.end(), rng); todo = next; pf = min(pf * 1.25, CAP);
  }
  auto noise = [&] { double s = 0; for (auto &n : M) s += hears(n); return s; };
  auto heard = [&](const Net &n) { return hears(n) * n.stiff / 3; };
  auto length = [&](const Net &n) { double w = 1.5 * n.vias.size(); for (auto &v : n.seg) w += G * v.size(); return w; };
  if (!bad && !fails) { hard = true; pf = 0; SHY = 50; for (auto &h : hist) fill(h.begin(), h.end(), 0);   // legal: now shorten, never crossing
    stable_sort(order.begin(), order.end(), [&](int a, int b) { return (M[a].tone == 2) > (M[b].tone == 2); });
    for (int r = 0; r < 8 && el() < seconds * 1.5; r++) { double w = wire(), z = noise();
      for (int i : order) { Net keep = M[i]; stamp(M[i], -1); shine(M[i], -1); if (!routeNet(i)) M[i] = keep; stamp(M[i], 1); shine(M[i], 1); }
      double u = wire(), y = noise(); fprintf(stderr, "shorten %.0f -> %.0f mm, pickup %.1f -> %.1f mm, %.0f s\n", w, u, z, y, el()); if (r && u > w * .998 && y > z * .98) break; }
    // Now take one net at a time, mostly the one that picks up most, rip it up with all its neighbours and settle them again.
    // The result stays only if it is better.
    vector<float> flat(N, 0); vector<int> tries(nn, 0); int done = 0, kept = 0; double first = noise(); vector<char> close(N);
    while (done < POLISH && el() < seconds * 3) {
      int v = -1; double top = -1; for (int i = 0; i < nn; i++) if (M[i].tone == 2 && !M[i].plane) { double k = (heard(M[i]) + .04 * length(M[i])) / (1 + tries[i]) * (.5 + rng() % 1000 / 1000.); if (k > top) { top = k; v = i; } }
      if (v < 0) break; tries[v]++; done++;
      fill(close.begin(), close.end(), 0); int R = 8 + rng() % 14;
      auto mark1 = [&](int c) { int x = c % NX, y = c / NX; for (int b = max(0, y - R); b <= min(NY - 1, y + R); b++) for (int a = max(0, x - R); a <= min(NX - 1, x + R); a++) close[id(a, b)] = 1; };
      for (auto &s : M[v].seg) for (size_t k = 0; k < s.size(); k += 3) mark1(s[k] % N); for (auto &g : M[v].groups) for (int p : g) mark1(P[p].cells[P[p].cells.size() / 2]);
      vector<int> set{v}; for (int i = 0; i < nn; i++) if (i != v && !M[i].plane) { bool in = false; for (auto &s : M[i].seg) for (size_t k = 0; k < s.size() && !in; k += 3) in = close[s[k] % N]; if (in) set.push_back(i); }
      if (set.size() > 32) continue;
      vector<Net> keep; double before = 0; for (int i : set) { keep.push_back(M[i]); before += length(M[i]); } for (auto &n : M) before += 8 * heard(n);
      hard = false; pf = 4; for (auto &h : hist) h = flat; shuffle(set.begin() + 1, set.end(), rng);
      for (int i : set) { stamp(M[i], -1); shine(M[i], -1); M[i].seg.clear(); M[i].segCls.clear(); M[i].vias.clear(); }
      for (int l = 0; l < 2; l++) still[l] = occ[l]; walls = true;
      bool ok = false; vector<int> go = set; size_t least = 999; for (int r = 0, idle = 0; r < 24 && !ok && idle < 12; r++) {
        for (int i : go) { if (r) { stamp(M[i], -1); shine(M[i], -1); } routeNet(i); stamp(M[i], 1); shine(M[i], 1); }
        go.clear(); for (int i : set) if (conflicts(M[i], true, .5) || M[i].fails) go.push_back(i); ok = go.empty(); if (go.size() < least) { least = go.size(); idle = 0; } else idle++; pf = min(pf * 1.6, 2000.); shuffle(go.begin(), go.end(), rng); }
      double after = 0; if (ok) { for (int i : set) after += length(M[i]); for (auto &n : M) after += 8 * heard(n); }
      if (ok && after < before - .05) { kept++; tries[v] = 0; }
      else { for (int i : set) { stamp(M[i], -1); shine(M[i], -1); } sort(keep.begin(), keep.end(), [](const Net &a, const Net &b) { return a.name < b.name; }); for (int i : set) { for (auto &n : keep) if (n.name == M[i].name) M[i] = n; stamp(M[i], 1); shine(M[i], 1); } } }
    walls = false; hard = true; fprintf(stderr, "polish: %d of %d tries kept, %.0f s, %.0f mm, pickup %.1f -> %.1f mm\n", kept, done, el(), wire(), first, noise()); }
  int left = 0; for (auto &n : M) { left += conflicts(n, false, 0) + n.fails; if (conflicts(n, false, 0) || n.fails) fprintf(stderr, "open %s\n", n.name.c_str()); }
  // Ground stitching: one via about every 5 mm wherever there is room, to tie the outer pours to the plane.
  if (!left) for (int i = 0; i < nn; i++) if (M[i].name == "GND") { int added = 0; for (int y = 25; y < NY; y += 50) for (int x = 25; x < NX; x += 50) { int pick = -1; double d = 1e9;
      for (int b = -18; b <= 18; b++) for (int a = -18; a <= 18; a++) { int u = x + a, v = y + b; if (u < 0 || v < 0 || u >= NX || v >= NY) continue; int c = id(u, v); if (hypot(a, b) < d && viaStatic(c, i) && edgeOK(c, VIA / 2) && !occ[0][nc - 1][c] && !occ[1][nc - 1][c]) { d = hypot(a, b); pick = c; } }
      if (pick >= 0) { stamp(M[i], -1); M[i].vias.push_back(pick); stamp(M[i], 1); added++; } } fprintf(stderr, "%d stitching vias\n", added); }
  for (int i = 0; i < nn; i++) { Net &n = M[i]; auto X = [&](int c) { return X0 + (c % NX) * G; }; auto Y = [&](int c) { return Y0 + (c / NX) * G; };
    for (size_t s = 0; s < n.seg.size(); s++) { auto &v = n.seg[s]; size_t a = 0; while (a + 1 < v.size()) { if (v[a] / N != v[a + 1] / N) { a++; continue; } int d = v[a + 1] - v[a]; size_t b = a + 1; while (b + 1 < v.size() && v[b + 1] - v[b] == d && v[b + 1] / N == v[a] / N) b++;
        printf("T %d %d %.3f %.3f %.3f %.3f %.3f\n", i, v[a] / N, X(v[a] % N), Y(v[a] % N), X(v[b] % N), Y(v[b] % N), 2 * HW[n.segCls[s]]); a = b; } }
    for (int v : n.vias) printf("V %d %.3f %.3f\n", i, X(v), Y(v)); }
  { double bad = 0; int holes = 0; for (auto &n : M) if (n.tone == 2) { for (auto &v : n.seg) for (int q : v) if (q / N == 1 && over[q % N] > behind(clear)) bad += G; for (int v : n.vias) holes += over[v] > behind(clear); }
    fprintf(stderr, "quiet nets behind a supply: %.1f mm, %d vias\n", bad, holes); vector<pair<double,int>> t; double all = 0; for (int i = 0; i < nn; i++) if (M[i].tone == 2) { t.push_back({heard(M[i]), i}); all += heard(M[i]); }
    sort(t.rbegin(), t.rend()); t.resize(min<size_t>(12, t.size())); fprintf(stderr, "weighted pickup %.0f, most in ", all); for (size_t i = 0; i < t.size(); i++) fprintf(stderr, "%s %.1f%s", M[t[i].second].name.c_str(), t[i].first, i + 1 < t.size() ? ", " : "\n"); }
  fprintf(stderr, "%s after %d rounds, %.0f s, %.0f mm\n", left ? "INCOMPLETE" : "COMPLETE", it + 1, el(), wire()); return left ? 1 : 0;
}
