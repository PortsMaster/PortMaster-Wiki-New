// The Discover screen's shelves, made from discover_shelves.json the way PortMaster-Info's tools/port_trends.py
// makes them (build_shelf, build_shelves, shelf_required). The Discover Shelf Editor uses it to show what a
// shelves file will publish; tests/discover_shelves_test.py runs both on the same shelves and checks they agree.
// Change one, change the other.
//
// Also here: what PortMaster then shows on a device for each published shelf (hm_featured.discover_shelves in
// PortMaster-GUI), without the device's own limits.
//
// Plain functions, no DOM: loads in a page (window.DiscoverShelves) and in node (module.exports).

(function (root) {
  'use strict';

  // port_trends.py's SHELF_FIELDS, SHELF_DATE_FIELDS and LIST_LENGTH. Devices rank a date field's shelf by the
  // port's own date in ports.json, newest first, instead of by port_trends.json's numbers.
  const SHELF_FIELDS = ['trend', 'new', 'd7', 'd30', 'total', 'added', 'updated'];
  const SHELF_DATE_FIELDS = { added: 'date_added', updated: 'date_updated' };
  const LIST_LENGTH = 30;

  // PortMaster-GUI's DISCOVER_SHELF_LENGTH, DISCOVER_SHELF_MIN and DISCOVER_MODES.
  const SHELF_LENGTH = 20;
  const SHELF_MIN = 3;
  const MODES = { all: [], rtr: ['rtr'], files: ['!rtr'] };

  class ShelfError extends Error {}

  // ---- Python's rules, where JavaScript's differ.

  function isDict(value) {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
  }

  function isInt(value) {
    return typeof value === 'number' && Number.isInteger(value);
  }

  function truthy(value) {
    if (Array.isArray(value)) return value.length > 0;
    if (isDict(value)) return Object.keys(value).length > 0;
    return Boolean(value);
  }

  // list(value): a string's characters, an object's keys.
  function pyList(value) {
    if (Array.isArray(value)) return value.slice();
    if (typeof value === 'string') return Array.from(value);
    if (isDict(value)) return Object.keys(value);
    throw new ShelfError(`'${typeName(value)}' object is not iterable`);
  }

  function typeName(value) {
    if (value === null || value === undefined) return 'NoneType';
    if (typeof value === 'boolean') return 'bool';
    if (typeof value === 'number') return isInt(value) ? 'int' : 'float';
    if (typeof value === 'string') return 'str';
    if (Array.isArray(value)) return 'list';
    return 'dict';
  }

  function reprString(text) {
    const quote = text.includes("'") && !text.includes('"') ? '"' : "'";
    let out = '';
    for (const ch of text) {
      const code = ch.codePointAt(0);
      if (ch === '\\') out += '\\\\';
      else if (ch === quote) out += '\\' + ch;
      else if (ch === '\n') out += '\\n';
      else if (ch === '\r') out += '\\r';
      else if (ch === '\t') out += '\\t';
      else if (code < 0x20 || code === 0x7f) out += '\\x' + code.toString(16).padStart(2, '0');
      else out += ch;
    }
    return quote + out + quote;
  }

  // repr(value), as Python prints it in a warning.
  function repr(value) {
    if (value === null || value === undefined) return 'None';
    if (value === true) return 'True';
    if (value === false) return 'False';
    if (typeof value === 'number') {
      if (isInt(value)) return String(value);
      const text = String(value);
      return /[.e]/.test(text) ? text.replace(/e\+?/, 'e+').replace('e+-', 'e-') : text + '.0';
    }
    if (typeof value === 'string') return reprString(value);
    if (Array.isArray(value)) return '[' + value.map(repr).join(', ') + ']';
    return '{' + Object.entries(value).map(([k, v]) => repr(k) + ': ' + repr(v)).join(', ') + '}';
  }

  // str(value): text as it is, anything else as repr.
  function str(value) {
    return typeof value === 'string' ? value : repr(value);
  }

  // str.casefold(), near enough: upper first folds ß to ss.
  function casefold(text) {
    return text.toUpperCase().toLowerCase();
  }

  // ---- "requires" conditions.

  const OPERATORS = ['==', '!=', '<', '<=', '>', '>=', 'in'];

  // What conditions can test, on a 'YYYY-MM-DD' day.
  function shelfValues(day) {
    const [year, month, date] = day.split('-').map(Number);
    const weekday = new Date(Date.UTC(year, month - 1, date)).getUTCDay();
    return {
      'date.year': year, 'date.month': month, 'date.day': date,
      'date.weekday': weekday === 0 ? 7 : weekday,  // 1 Monday .. 7 Sunday
    };
  }

  // shelf_number: int(value) where Python's int() takes it.
  function shelfNumber(value) {
    if (Array.isArray(value)) return value.map(shelfNumber);
    if (typeof value === 'boolean') return value ? 1 : 0;
    if (typeof value === 'number' && Number.isFinite(value)) return Math.trunc(value);
    if (typeof value === 'string' && /^\s*[+-]?\d+(_\d+)*\s*$/.test(value)) return parseInt(value.replace(/_/g, ''), 10);
    return value;
  }

  function sameValue(a, b) {
    return isInt(b) && a === b;
  }

  // One operator on a date value (always a whole number) and an operand; a TypeError's text as Python words it.
  function compare(operator, a, b) {
    if (operator === '==') return sameValue(a, b);
    if (operator === '!=') return !sameValue(a, b);
    if (operator === 'in') {
      if (Array.isArray(b)) return b.some(item => sameValue(a, item));
      if (isDict(b)) return false;  // a dict's keys are text, never a number
      if (typeof b === 'string') throw new TypeError("'in <string>' requires string as left operand, not int");
      throw new TypeError(`argument of type '${typeName(b)}' is not iterable`);
    }
    if (!isInt(b)) {
      throw new TypeError(`'${operator}' not supported between instances of 'int' and '${typeName(b)}'`);
    }
    return { '<': a < b, '<=': a <= b, '>': a > b, '>=': a >= b }[operator];
  }

  // True if every condition holds; ShelfError for one that can't be checked.
  function shelfRequired(requires, values) {
    for (const condition of truthy(requires) ? pyList(requires) : []) {
      if (!(Array.isArray(condition) && condition.length === 3)) {
        throw new ShelfError(`a condition must be [value, operator, operand]: ${repr(condition)}`);
      }

      const [name, operator, operand] = condition;
      if (typeof name !== 'string' || !(name in values)) {
        throw new ShelfError(`unknown value ${repr(name)} (one of ${Object.keys(values).join(', ')})`);
      }
      if (!OPERATORS.includes(operator)) {
        throw new ShelfError(`unknown operator ${repr(operator)} (one of ${OPERATORS.join(' ')})`);
      }

      let holds;
      try {
        holds = compare(operator, values[name], shelfNumber(operand));
      } catch (err) {
        throw new ShelfError(`can't check ${repr(condition)}: ${err.message}`);
      }
      if (!holds) return false;
    }
    return true;
  }

  // ---- Shelves.

  function nameId(name) {
    return typeof name === 'string' ? name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') : '';
  }

  function portAttr(port, key, fallback) {
    const attr = isDict(port) ? port.attr : null;
    if (!isDict(attr) || !(key in attr)) return fallback;
    return attr[key];
  }

  function get(entry, key, fallback) {
    return key in entry ? entry[key] : fallback;
  }

  // port_trends.py's top(): the best `length` ports with a score above 0, best first, ties by name.
  function top(scores, key, length, only) {
    const picked = [];
    for (const [name, entry] of Object.entries(scores)) {
      const value = isDict(entry) && key in entry ? entry[key] : 0;
      if (value > 0 && (!only || only(name))) picked.push([value, name]);
    }
    picked.sort((x, y) => (y[0] - x[0]) || (x[1] < y[1] ? -1 : x[1] > y[1] ? 1 : 0));
    return picked.slice(0, length === undefined ? LIST_LENGTH : length).map(item => item[1]);
  }

  function rankedShelf(shelfId, entry) {
    const field = entry.field;
    if (!SHELF_FIELDS.includes(field)) {
      throw new ShelfError(`"field" must be one of ${SHELF_FIELDS.join(', ')}`);
    }

    const filters = truthy(entry.filters) ? entry.filters : [];
    if (!Array.isArray(filters) || !filters.every(value => typeof value === 'string')) {
      throw new ShelfError('"filters" must be a list of text');
    }

    if (!('name' in entry)) throw new ShelfError("KeyError: 'name'");
    const shelf = { id: shelfId, name: entry.name, description: get(entry, 'description', ''), field };
    if (filters.length) shelf.filters = filters.slice();
    return shelf;
  }

  // The shelves one discover_shelves.json entry makes: several for a genres entry, none when its "requires" don't
  // hold. Throws ShelfError for an entry that can't be used; warn(text) for a hand-made shelf's unknown ports.
  function buildShelf(entry, scores, portsJson, values, warn) {
    if (!isDict(entry)) throw new ShelfError('not an object');

    const shelfId = truthy(entry.id) ? entry.id : nameId(entry.name);
    if (!truthy(shelfId)) throw new ShelfError('needs an "id" or a "name"');

    if (!shelfRequired(entry.requires, values)) return [];

    if ('genres' in entry) {
      if (!isDict(entry.genres)) throw new ShelfError('"genres" must be an object');

      const ports = isDict(portsJson.ports) ? portsJson.ports : {};
      const field = get(entry, 'field', 'd30');
      const minPorts = get(entry, 'min_ports', 5);
      const result = [];
      for (const [genre, given] of Object.entries(entry.genres)) {
        const info = isDict(given) ? given : {};
        const inGenre = name => {
          const genres = portAttr(ports[name] || {}, 'genres');
          return (truthy(genres) ? genres : []).includes(genre);
        };

        if (top(scores, field, LIST_LENGTH, inGenre).length < minPorts) continue;

        result.push(rankedShelf(`genre-${genre}`, {
          name: get(info, 'name', genre), description: get(info, 'description', ''),
          field, filters: [genre].concat(pyList(truthy(entry.filters) ? entry.filters : [])),
        }));
      }
      return result;
    }

    if (typeof entry.name !== 'string') throw new ShelfError('needs a "name"');

    if ('porter' in entry) {
      if (typeof entry.porter !== 'string') throw new ShelfError('"porter" must be text');
      return [rankedShelf(shelfId, Object.assign({}, entry, {
        filters: [casefold(entry.porter)].concat(pyList(truthy(entry.filters) ? entry.filters : [])),
        field: get(entry, 'field', 'd30'),
      }))];
    }

    if ('ports' in entry) {
      if (!Array.isArray(entry.ports)) throw new ShelfError('"ports" must be a list');

      const known = isDict(portsJson.ports) ? portsJson.ports : {};
      const ports = [];
      for (const portName of entry.ports) {
        if (typeof portName === 'string' && portName in known && !ports.includes(portName)) {
          ports.push(portName);
        } else {
          warn(`Warning: shelf ${str(shelfId)}: unknown or repeated port ${repr(portName)}`);
        }
      }
      if (!ports.length) return [];

      const shelf = { id: shelfId, name: entry.name, description: get(entry, 'description', ''), ports };
      if (truthy(entry.filters)) shelf.filters = pyList(entry.filters);
      return [shelf];
    }

    return [rankedShelf(shelfId, entry)];
  }

  // build_shelves(): every entry of a discover_shelves.json ({"shelves": [...]}), as of `day` ('YYYY-MM-DD').
  // Returns {shelves, warnings, entries}: entries[i] is {shelves, error, skipped} for the file's i-th entry.
  // Throws ShelfError when the file itself can't be used.
  function buildShelves(data, scores, portsJson, day, fileName) {
    fileName = fileName || 'discover_shelves.json';
    const entries = isDict(data) ? data.shelves : undefined;
    if (!isDict(data)) throw new ShelfError(`${fileName}: 'list' object has no attribute 'get'`);
    if (!Array.isArray(entries)) throw new ShelfError(`${fileName}: needs a "shelves" list`);

    const values = shelfValues(day);
    const shelves = [];
    const warnings = [];
    const results = [];
    entries.forEach((entry, index) => {
      const own = [];
      const warn = text => { warnings.push(text); own.push(text); };
      try {
        const made = buildShelf(entry, scores, portsJson, values, warn);
        shelves.push(...made);
        results.push({ shelves: made, error: null, warnings: own });
      } catch (err) {
        if (!(err instanceof ShelfError)) throw err;
        let label = null;
        if (isDict(entry)) label = truthy(entry.id) ? entry.id : get(entry, 'name', null);
        warnings.push(`Warning: ${fileName} shelf ${index + 1} (${str(label)}): skipped, ${err.message}`);
        results.push({ shelves: [], error: err.message, warnings: own });
      }
    });

    return { shelves, warnings, entries: results };
  }

  // ---- What a device shows: PortMaster-GUI's discover_shelves(), for every device at once.

  // The filter words a port matches (hm_ports.port_info_attrs): genres, porters, runtimes, rtr or !rtr, exp.
  const RUNTIME_FILTERS = {
    godot: 'godot', frt: 'godot', mono: 'mono', rlvm: 'rlvm', solarus: 'solarus',
    jdk11: 'jre', jre: 'jre', weston: 'weston', mesa: 'mesa',
  };

  function portFilterWords(port) {
    const words = new Set();
    let runtimes = portAttr(port, 'runtime', []) || [];
    if (typeof runtimes === 'string') runtimes = [runtimes];
    for (const [key, word] of Object.entries(RUNTIME_FILTERS)) {
      if (runtimes.some(runtime => typeof runtime === 'string' && runtime.includes(key))) words.add(word);
    }
    for (const genre of portAttr(port, 'genres', []) || []) words.add(casefold(String(genre)));
    for (const porter of portAttr(port, 'porter', []) || []) words.add(casefold(String(porter)));
    words.add(portAttr(port, 'rtr', false) ? 'rtr' : '!rtr');
    if (portAttr(port, 'exp', false)) words.add('exp');
    return words;
  }

  // Each published shelf as PortMaster shows it: [{shelf, ports: [port name...], shown, reason}]. A ranked shelf
  // ranks ports by its field (port_trends.json's numbers); a hand-made one keeps its order. Either is hidden with
  // fewer than SHELF_MIN ports. `mode` is a MODES key, the Ready to Run choice.
  function deviceShelves(shelves, trendsPorts, portsJson, mode) {
    const ports = isDict(portsJson.ports) ? portsJson.ports : {};
    const extra = MODES[mode] || [];
    const words = {};
    const matches = (name, filters) => {
      if (!(name in ports)) return false;
      if (!words[name]) words[name] = portFilterWords(ports[name]);
      return filters.every(filter => words[name].has(casefold(filter)));
    };

    return shelves.map(shelf => {
      const filters = (shelf.filters || []).concat(extra);
      let list;
      if (Array.isArray(shelf.ports)) {
        list = shelf.ports.filter(name => matches(name, filters));
      } else if (shelf.field in SHELF_DATE_FIELDS) {
        // hm_featured._discover_value: the date as text, newest first, ties by name.
        const key = SHELF_DATE_FIELDS[shelf.field];
        const dated = [];
        for (const name of Object.keys(ports)) {
          const source = isDict(ports[name].source) ? ports[name].source : {};
          if (source[key] && matches(name, filters)) dated.push([String(source[key]), name]);
        }
        dated.sort((x, y) => (x[0] < y[0] ? 1 : x[0] > y[0] ? -1 : 0) || (x[1] < y[1] ? -1 : x[1] > y[1] ? 1 : 0));
        list = dated.slice(0, SHELF_LENGTH).map(item => item[1]);
      } else {
        list = top(trendsPorts, shelf.field, SHELF_LENGTH, name => matches(name, filters));
      }
      const shown = list.length >= SHELF_MIN;
      return {
        shelf,
        ports: list,
        shown,
        reason: shown ? '' : `only ${list.length} port${list.length === 1 ? '' : 's'} (needs ${SHELF_MIN})`,
      };
    });
  }

  const api = {
    SHELF_FIELDS, SHELF_DATE_FIELDS, LIST_LENGTH, SHELF_LENGTH, SHELF_MIN, MODES, OPERATORS, ShelfError,
    shelfValues, shelfRequired, buildShelf, buildShelves, nameId, top, repr, casefold, deviceShelves,
    portFilterWords,
  };

  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.DiscoverShelves = api;
})(typeof window !== 'undefined' ? window : globalThis);
