#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <queue>
#include <random>
#include <string>
#include <vector>
using namespace std;
#ifndef SIGNAL_LAYERS
#define SIGNAL_LAYERS 2
#endif
// Tenths of a mm. One record per layer and lattice point.
#ifndef GRID_WIDTH
#define GRID_WIDTH 512
#endif
const int W = GRID_WIDTH, H = 1210, N = W * H, L = SIGNAL_LAYERS, INF = 1e9;
int xy(int id) { return id % N; }
int X(int id) { return id % W; }
int Y(int id) { return xy(id) / W; }
int Z(int id) { return id / N; }
struct Cell {
  int hard[3] = {}, demand[3] = {}, hist = 0;
  int cost = INF, prev = -1, dir = -1;
  bool ok(int net, int w) { return !hard[w] || hard[w] == net; }
  void obs(int net, int w) {
    if (!hard[w])
      hard[w] = net;
    else if (hard[w] != net)
      hard[w] = -1;
  }
} grid[N * L];
struct Via {
  int demand = 0, hist = 0;
  bool blocked = false;
  int own = 0;
  bool plane = false;
} vg[N];
struct Pad {
  string ref;
  int id, n, z, w, plane, priority;
};
// P4 tags are read only when the exchange file requests the tighter routing policy.
bool audio = false;
enum Role { Ordinary, Sensitive, Output, Meter, Input };
map<int, Role> roles;
int halo[5][N * L];
// Face has no inner plane. Discourage other signals under audio runs.
int underAudio[N * L], underSignal[N * L];
map<string, Pad> pads;
map<int, vector<Pad>> nets;
map<string, string> pairs;
map<string, string> feedback;
double rad[] = {.75, 1.1, 2.5};
int dirs[] = {1, W, -1, -W, W + 1, W - 1, -W + 1, -W - 1};
struct Step {
  int a, b, w;
};
struct Tree {
  int net, w;
  vector<Pad> ends;
  vector<Step> path;
  vector<int> vias;
  vector<pair<int, int>> points;
  int fails = 0, priority = 1;
  Role role = Ordinary;
  string separateBranch;
};
vector<Tree> trees;
vector<int> dilation[4][4];
void init() {
  int xmax;
  cin >> xmax;
  assert(xmax > 0 && xmax < W - 8);
  for (int i = 0; i < 4; i++)
    for (int j = 0; j < 4; j++) {
      double lim = (i == 3 ? 2.5 : rad[i]) + (j == 3 ? 2.5 : rad[j]) + 1.5;
      for (int x = -7; x <= 7; x++)
        for (int y = -7; y <= 7; y++)
          if (hypot(x, y) < lim - 1e-6)
            dilation[i][j].push_back(x + W * y);
    }
  for (int id = 0; id < N * L; id++) {
    // Allow room for depanelisation. The original mixer input uses x = 500.
    double edge = min({X(id) - (xmax == 500 ? 5.5 : 6.5),
                       (xmax == 500 ? 499.3 : xmax - 5.) - X(id),
                       Y(id) - 92.5, 1192.5 - Y(id)});
    for (int w = 0; w < 3; w++)
      if (edge < 3.15 + rad[w])
        grid[id].obs(-1, w);
    if (edge < 5.6)
      vg[xy(id)].blocked = true;
  }

  string token, r;
  while (cin >> token >> r) {
    if (token == "audio") {
      audio = true;
      string kind;
      cin >> kind;
      roles[stoi(r)] = kind == "sense"   ? Sensitive
                       : kind == "meter" ? Meter
                       : kind == "input" ? Input
                                         : Output;
      continue;
    }
    if (token == "feedback") {
      string cap;
      cin >> cap;
      feedback[r] = cap;
      continue;
    }
    if (token == "pair") {
      string s;
      cin >> s;
      pairs[r] = s;
      pairs[s] = r;
      continue;
    }
    double x, y, rx, ry;
    int circle, n, z, w, plane, priority;
    cin >> n >> z >> x >> y >> rx >> ry >> circle >> w >> plane >> priority;

    Pad pad{r, int(round(y)) * W + int(round(x)), n, z, w, plane, priority};
    pads[r] = pad;
    if (plane && z < 0)
      vg[pad.id].plane = true;
    if (n > 0)
      nets[n].push_back(pad);
    double rr = circle ? min(rx, ry) : 0;
    for (int i = max(0, int(x - rx - 7)); i <= min(W - 1, int(x + rx + 7)); i++)
      for (int j = max(0, int(y - ry - 7)); j <= min(H - 1, int(y + ry + 7)); j++) {
        double d = hypot(max(0., abs(i - x) - rx + rr), max(0., abs(j - y) - ry + rr)) - rr;
        int q = j * W + i;
        if (audio && L == 2 && !plane && z >= 0 && d < 2.5)
          underSignal[q + (1 - z) * N]++;
        if (d < (n < 0 ? 4.65 : 4.05))
          vg[q].blocked = true;
        for (int a = 0; a < 3; a++)
          if (d < rad[a] + (n < 0 ? 2.16 : 1.55))
            for (int k = 0; k < L; k++)
              if (z < 0 || z == k)
                grid[q + k * N].obs(n, a);
      }
  }
  for (auto &[n, list] : nets)
    if (list.size() > 1) {
      int w = list[0].w;
      Tree tree{n, w, {}};
      tree.priority = list[0].priority;
      tree.role = roles[n];
      if (tree.role == Sensitive)
        tree.priority = max(tree.priority, 4);
      // Start at the connector or rail source. Grow the tree in Prim order.
      auto a = find_if(list.begin(), list.end(), [xmax](auto p) {
        return (xmax != 500 && p.w == 2 && (p.ref == "U705.3" || p.ref == "U701.3")) ||
               p.ref == "FB701.2" || p.ref == "FB702.2" || p.ref == "U712.3" ||
               p.ref.substr(0, 5) == "J708." || p.ref == "J709.6" ||
               (audio && (p.ref == "J710.32" || p.ref == "J710.34"));
      });
      if (a != list.end())
        iter_swap(list.begin(), a);
      while (list.size()) {
        auto p = list[0];
        tree.ends.push_back(p);
        list.erase(list.begin());
        if (pairs.count(p.ref)) {
          auto it =
              find_if(list.begin(), list.end(), [&](auto q) { return q.ref == pairs[p.ref]; });
          assert(it != list.end());
          tree.ends.push_back(*it);
          list.erase(it);
          if (p.ref[0] == 'U' && !(audio && (p.ref == "U712.3" || (xmax != 500 && p.ref.back() == '3'))))
            iter_swap(tree.ends.end() - 2, tree.ends.end() - 1);
        }
        if (list.empty())
          break;
        int near = INF, k = 0;
        for (int i = 0; i < (int)list.size(); ++i)
          for (auto &u : tree.ends) {
            auto &v = list[i];
            int d = abs(X(u.id) - X(v.id)) + abs(Y(u.id) - Y(v.id)) +
                    (u.z * v.z == 0 && u.z + v.z == 1 ? 15 : 0);
            if (d < near) {
              near = d;
              k = i;
            }
          }
        swap(list[0], list[k]);
      }
      if (audio && L == 3 && w == 2) {
        // Keep headphone and Face loads on their own branches from the
        // filtered supplies. Preserve the order of local capacitor/IC pairs.
        auto branch = stable_partition(tree.ends.begin(), tree.ends.end(), [](const Pad &p) {
          return p.ref != "C734.1" && p.ref != "C735.1" && p.ref.substr(0, 5) != "U709." &&
                 p.ref.substr(0, 4) != "J711" && p.ref.substr(0, 4) != "J712";
        });
        if (branch != tree.ends.end()) {
          assert(tree.ends.front().z == 0);
          tree.separateBranch = branch->ref;
        }
      }
      trees.push_back(tree);
    }
}
void stamp(const Tree &t, int d) {
  for (auto [id, w] : t.points) {
    if (audio && L == 2 && !t.ends.front().plane) {
      int back = xy(id) + (1 - Z(id)) * N;
      for (int u : dilation[w][0]) {
        underSignal[back + u] += d;
        if (t.role == Input || t.role == Output)
          underAudio[back + u] += d;
      }
    }
    if (t.role != Ordinary)
      for (int u : dilation[3][3])
        halo[t.role][id + u] += d;
    for (int i = 0; i < 3; i++)
      for (int u : dilation[w][i])
        grid[id + u].demand[i] += d;
    for (int u : dilation[w][3])
      vg[xy(id) + u].demand += d;
  }
  for (int id : t.vias) {
    for (int i = 0; i < 3; i++)
      for (int u : dilation[3][i])
        for (int j = 0; j < L; j++)
          grid[id + u + j * N].demand[i] += d;
    for (int u : dilation[3][3])
      vg[id + u].demand += d;
  }
}
int distance(int a, int b) {
  int x = abs(X(a) - X(b)), y = abs(Y(a) - Y(b));
  return 10 * max(x, y) + 4 * min(x, y);
}
struct Rec {
  int f, c, id;
  bool operator<(const Rec &r) const { return f > r.f || (f == r.f && c < r.c); }
};
vector<int> used;
int penalty = 0;
bool polish = false;
bool search(Tree &t, const vector<int> &src, Pad target, bool direct) {
  priority_queue<Rec> pq;
  int goal = target.id, n = t.net, width = t.w;
  auto push = [&](int q, int cost, int prev, int dir) {
    auto &g = grid[q];
    if (g.cost == INF)
      used.push_back(q);
    g.cost = cost;
    g.prev = prev;
    g.dir = dir;
    int h = distance(q, goal);
    if (target.z >= 0 && target.z != Z(q))
      h += 220;
    pq.push({cost + (target.plane ? 0 : h * 11 / 10), cost, q});
  };
  for (int q : src)
    if (grid[q].ok(n, width))
      push(q, 0, -1, -1);
  int dest = -1, best = INF;
  bool drill = false;
  while (!pq.empty()) {
    auto [f, c, id] = pq.top();
    pq.pop();
    if (grid[id].cost != c)
      continue;
    if (target.plane) {
      auto &v = vg[xy(id)];
      if (c >= best)
        break;
      if (v.plane) {
        dest = id;
        drill = false;
        break;
      }
      if (!v.blocked && !v.own && (!polish || !v.demand)) {
        int d = c + (polish ? 130 : 85 + v.hist) + (v.demand ? penalty * 5 : 0);
        if (d < best) {
          best = d;
          dest = id;
          drill = true;
        }
      }
    } else if (xy(id) == goal && (target.z < 0 || Z(id) == target.z)) {
      dest = id;
      break;
    }
    int from = grid[id].dir;
    for (int i = 0; i < 8; i++) {
      int q = id + dirs[i];
      auto &a = grid[q];
      int cost = c + (i < 4 ? 10 : 14) + (from >= 0 && from < 8 && from != i ? 25 : 0);
      if (cost >= a.cost)
        continue;
      if (!a.ok(n, width))
        continue;
      if (polish && a.demand[width])
        continue;
      if (!direct) {
        if (audio && L == 2 && !t.ends.front().plane &&
            (underAudio[q] || ((t.role == Input || t.role == Output) && underSignal[q])))
          cost += 10;
        if ((t.role == Output && (halo[Meter][q] || halo[Sensitive][q])) ||
            ((t.role == Sensitive || t.role == Meter) && halo[Output][q]))
          cost += t.role == Sensitive ? 4 : 20;
        else if ((t.role == Input &&
                  (halo[Output][q] || halo[Sensitive][q] || halo[Meter][q] || halo[Input][q])) ||
                 (t.role != Ordinary && halo[Input][q]))
          cost += t.role == Sensitive ? 3 : 12;
        else if (t.role == Output && halo[Output][q])
          cost += 4;
        else if (t.role == Ordinary && halo[Sensitive][q])
          cost += 3;
        cost += ((polish ? 0 : a.hist) +
                 (a.demand[width] > 0 ? penalty + min(25, a.demand[width]) : 0)) /
                t.priority;
      }
      if (cost < a.cost)
        push(q, cost, id, i);
    }
    int site = xy(id);
    auto &v = vg[site];
    if (target.plane || v.blocked || v.own || direct || from == 8 || t.role == Sensitive)
      continue;
    if (polish && v.demand)
      continue;
    int cost =
        c + (polish ? 600
                    : 265 * t.priority + (v.hist + (v.demand > 0 ? penalty * 5 : 0)) / t.priority);
    for (int j = 0; j < L; j++) {
      int q = site + j * N;
      if (grid[q].cost > cost)
        push(q, cost, id, 8);
    }
  }
  for (auto q : used)
    grid[q].cost = INF;
  used.clear();
  if (dest < 0)
    return false;
  if (drill) {
    int u = xy(dest);
    t.vias.push_back(u);
    vg[u].plane = true;
    for (int v : dilation[3][3])
      vg[u + v].own++;
  }
  while (grid[dest].prev >= 0) {
    int dir = grid[dest].dir;
    int a = dest;
    if (dir == 8) {
      dest = grid[dest].prev;
      int u = xy(dest);
      t.vias.push_back(u);
      for (int v : dilation[3][3])
        vg[u + v].own++;
    } else {
      t.points.push_back({dest, width});
      do {
        dest = grid[dest].prev;
        t.points.push_back({dest, width});
      } while (grid[dest].dir == dir);
      t.path.push_back({a, dest, width});
    }
  }
  return true;
}
void solve(Tree &t) {
  t.path.clear();
  t.vias.clear();
  t.points.clear();
  t.fails = 0;
  vector<int> src;
  string last;
  for (auto &p : t.ends) {
    int z = p.z;
    if (p.plane) {
      if (z >= 0 && !search(t, {p.id + z * N}, p, false)) {
        t.fails = 1;
        if (!polish) {
          cerr << "no plane access " << p.ref << endl;
          exit(5);
        }
        break;
      }
      continue;
    }
    if (p.ref == t.separateBranch)
      src = {t.ends.front().id};
    if (src.size()) {
      size_t start = t.points.size();
      bool pair = pairs.count(p.ref) && pairs[p.ref] == last;
      if (feedback.count(p.ref)) {
        // Close each half of a feedback loop at its capacitor. Fix the output
        // links first. Negotiate the inverting links on that same layer.
        auto cap = pads.at(feedback.at(p.ref));
        assert(cap.ref == t.ends.front().ref && cap.n == p.n);
        if (!search(t, {cap.id + cap.z * N}, p, t.role != Sensitive)) {
          if (polish) {
            t.fails = 1;
            break;
          }
          cerr << "cannot close feedback at " << p.ref << endl;
          exit(6);
        }
      } else if (pair) {
        auto pad = pads[last];
        vector<int> from{pad.id + pad.z * N};
        int old = t.w;
        t.w = 1;
        if (!search(t, from, p, true)) {
          cerr << "cannot bypass " << last << " " << p.ref << endl;
          if (polish) {
            t.fails = 1;
            break;
          }
          exit(3);
        }
        t.w = old;
        // The narrow link is a leaf. Neither its points nor its far-end
        // pad may become a starting point for the next full-width branch.
        if (audio) {
          last = p.ref;
          continue;
        }
      } else if (!search(t, src, p, false)) {
        cerr << "cannot reach " << p.ref << " on net " << t.net << " width " << t.w << endl;
        if (polish) {
          t.fails = 1;
          break;
        }
        exit(4);
      }
      for (size_t j = start; j < t.points.size(); j++)
        src.push_back(t.points[j].first);
    }
    for (int j = 0; j < L; j++)
      if (z < 0 || z == j)
        src.push_back(p.id + j * N);
    last = p.ref;
  }
  for (int id : t.vias) {
    vg[id].plane = false;
    for (int v : dilation[3][3])
      vg[id + v].own--;
  }
}
int conflicts(Tree &t, bool age) {
  int n = 0;
  for (auto [q, w] : t.points)
    if (grid[q].demand[w]) {
      ++n;
      if (age)
        for (int v : dilation[0][0])
          grid[q + v].hist += (v == 0 ? 20 : 3);
    }
  for (int id : t.vias)
    if (vg[id].demand) {
      ++n;
      if (age) {
        for (int v : dilation[0][0])
          vg[id + v].hist += 85;
      }
    }
  return n;
}
void save(string path) {
  ofstream out(path);
  for (auto &t : trees) {
    for (auto [a, b, w] : t.path)
      out << t.net << " " << Z(a) << " " << X(a) << " " << Y(a) << " " << X(b) << " " << Y(b) << " "
          << w << "\n";
    for (int v : t.vias)
      out << t.net << " -1 " << X(v) << " " << Y(v) << " 0 0 0\n";
  }
}
int main(int argc, char **argv) {
  if (argc < 2 || argc > 3)
    return 2;
  init();
  mt19937 rng(argc > 2 ? atoi(argv[2]) : 761);
  stable_sort(trees.begin(), trees.end(),
              [](auto &a, auto &b) { return a.ends.size() > b.ends.size(); });
  vector<int> indices;
  for (int j = 0; j < trees.size(); j++)
    indices.push_back(j);
  int best = INF;
  for (int pass = 0; pass < 210; pass++) {
    penalty = min(360, 40 + pass * 7);
    if (pass > 40 && pass % 20 == 0) {
      // Unlock one side of recurrent congested crossings.
      penalty = 80;
      for (int j = 0; j < trees.size(); j++)
        if (rng() % 5 == 0)
          indices.push_back(j);
    }
    if (pass)
      shuffle(indices.begin(), indices.end(), rng);
    for (int j : indices) {
      auto &t = trees[j];
      stamp(t, -1);
      if (!pass || conflicts(t, false) || (pass > 40 && pass % 20 == 0))
        solve(t);
      stamp(t, 1);
    }
    int c = 0, via = 0, len = 0;
    indices.clear();
    for (int j = 0; j < trees.size(); j++) {
      auto &t = trees[j];
      stamp(t, -1);
      int f = conflicts(t, true);
      if (f) {
        c += f;
        indices.push_back(j);
      }
      stamp(t, 1);
      via += t.vias.size();
      for (auto [a, b, w] : t.path)
        len += distance(a, b);
    }
    cerr << "pass " << pass << " conflicts " << c << " trees " << indices.size() << " vias " << via
         << " mm " << len / 100 << " time " << double(clock()) / CLOCKS_PER_SEC;
    if (indices.size() < 15)
      for (int j : indices)
        cerr << " " << trees[j].net;
    cerr << endl;
    if (c < best)
      best = c;
    if (!c) {
      polish = true;
      auto metric = [](const Tree &t) {
        int sum = t.vias.size() * 600 + t.path.size() * 25;
        for (auto s : t.path)
          sum += distance(s.a, s.b);
        return sum;
      };
      for (int k = 0; k < 2; k++) {
        for (auto &t : trees) {
          if (t.ends.size() > 25)
            continue;
          stamp(t, -1);
          auto copy = t;
          solve(t);
          if (t.fails || metric(t) >= metric(copy) || conflicts(t, false))
            t = copy;
          stamp(t, 1);
        }
      }
      save(argv[1]);
      return 0;
    }
  }
  cerr << "Could not converge. Best residual count " << best << endl;
  return 1;
}
