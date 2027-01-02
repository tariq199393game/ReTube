// a big Xtream provider: 2,500 live, 9,500 films, 600 series
const http = require('http'), url = require('url');
const cats = n => Array.from({length: n}, (_, i) => ({category_id: String(i + 1), category_name: ['AR| عربي', 'EN| English', 'TR| تركي', 'KIDS| أطفال'][i % 4] + ' ' + i, parent_id: 0}));
const live = Array.from({length: 2500}, (_, i) => ({num: i + 1, name: 'قناة ' + i + ' HD', stream_type: 'live', stream_id: i + 1, stream_icon: 'http://127.0.0.1:8768/l/' + i + '.png', category_id: String(i % 40 + 1), epg_channel_id: null, added: '1700000000'}));
const vod = Array.from({length: 9500}, (_, i) => ({num: i + 1, name: 'فيلم رقم ' + i + ' (' + (1990 + i % 34) + ')', stream_type: 'movie', stream_id: 100000 + i, stream_icon: 'http://127.0.0.1:8768/m/' + i + '.jpg', rating: '6.5', category_id: String(i % 30 + 1), container_extension: 'mp4', added: String(1700000000 + i * 60)}));
const series = Array.from({length: 600}, (_, i) => ({num: i + 1, name: 'مسلسل ' + i, series_id: i + 1, cover: 'http://127.0.0.1:8768/s/' + i + '.jpg', plot: 'قصة المسلسل رقم ' + i + ' '.repeat(40), cast: 'ممثل ١، ممثل ٢', genre: 'دراما', releaseDate: '2020-01-01', rating: '7', category_id: String(i % 20 + 1), last_modified: String(1700000000 + i * 300)}));
const J = {get_live_categories: cats(40), get_vod_categories: cats(30), get_series_categories: cats(20), get_live_streams: live, get_vod_streams: vod, get_series: series};
http.createServer((q, r) => { const u = url.parse(q.url, true); r.setHeader('access-control-allow-origin', '*');
  if (u.pathname === '/player_api.php'){ const a = u.query.action; r.setHeader('content-type', 'application/json');
    if (!a) return r.end(JSON.stringify({user_info: {auth: 1, status: 'Active', exp_date: '2000000000', active_cons: '0', max_connections: '2'}, server_info: {url: '127.0.0.1', port: '8768'}}));
    return r.end(JSON.stringify(J[a] || [])); }
  r.writeHead(404); r.end(); }).listen(8768);
