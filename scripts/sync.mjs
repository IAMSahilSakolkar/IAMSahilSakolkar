import{writeFileSync}from"fs";
const user="IAMSahilSakolkar",token=process.env.GITHUB_TOKEN;
const api=async(url,body)=>{const r=await fetch("https://api.github.com"+url,{method:body?"POST":"GET",headers:token?{Authorization:`Bearer ${token}`}:{},body});if(!r.ok)throw Error(`${r.status} ${url}`);return r.json()};
const repos=[];for(let p=1;;p++){const b=await api(`/users/${user}/repos?per_page=100&page=${p}`);repos.push(...b);if(b.length<100)break}
const g=await api("/graphql",JSON.stringify({query:`{user(login:"${user}"){contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}`}));
if(g.errors)throw Error(g.errors[0].message);
const c=g.data.user.contributionsCollection,keys=["name","description","language","fork","stargazers_count","forks_count","pushed_at","created_at","html_url","homepage"];
writeFileSync("data.json",JSON.stringify({repos:repos.filter(r=>!/gesture/i.test(r.name+r.description)).map(r=>Object.fromEntries(keys.map(k=>[k,r[k]]))),commits:c.totalCommitContributions,total:c.contributionCalendar.totalContributions,days:c.contributionCalendar.weeks.flatMap(w=>w.contributionDays).map(d=>({date:d.date,count:d.contributionCount}))}));
