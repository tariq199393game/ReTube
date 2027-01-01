const http=require('http'),fs=require('fs');
const J={get_live_categories:[{category_id:'1',category_name:'قنوات Xtream'}],get_live_streams:[{name:'قناة Xtream الأولى',stream_id:5,category_id:'1'}],
 get_vod_categories:[{category_id:'2',category_name:'أفلام عربية'}],get_vod_streams:[{name:'فيلم Xtream التجريبي',stream_id:7,category_id:'2',container_extension:'mp4',added:'1798539007'},{name:'فيلم Xtream الثاني',stream_id:8,category_id:'2',container_extension:'mkv',added:'1767175807'}],
 get_series_info:{info:{plot:'قصة'},episodes:{'1':[{id:91,episode_num:1,title:'E1',container_extension:'mkv'},{id:92,episode_num:2,title:'E2',container_extension:'mkv'}],'2':[{id:93,episode_num:1,title:'E1',container_extension:'mp4'}]}},
 get_series_categories:[{category_id:'3',category_name:'مسلسلات'}],get_series:[{name:'مسلسل Xtream التجريبي',series_id:9,category_id:'3'}]};
http.createServer((q,r)=>{r.setHeader('Access-Control-Allow-Origin','*');
 if(q.url.startsWith('/list.m3u')){ r.setHeader('Content-Type','audio/x-mpegurl'); return r.end(fs.readFileSync(__dirname+'/list.m3u')); }
 if(q.url.startsWith('/page')){ r.setHeader('Content-Type','text/html'); return r.end('<html><body>login</body></html>'); }
 if(q.url.startsWith('/player_api.php')){const a=new URL(q.url,'http://x').searchParams.get('action'); r.setHeader('Content-Type','application/json'); return r.end(JSON.stringify(J[a]||[]));}
 r.statusCode=404; r.end();}).listen(8765);
