import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';

export default function ChartView({ bullish, bearish }) {
  const data = [
    { name: 'Bullish', value: bullish, color: '#10b981' }, // Tailwind emerald-500
    { name: 'Bearish', value: bearish, color: '#f43f5e' }  // Tailwind rose-500
  ];

  return (
    <div className="w-full h-48 flex items-center justify-center">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 20, right: 20, left: -25, bottom: 0 }}>
          <XAxis 
            dataKey="name" 
            stroke="#94a3b8" 
            fontSize={13} 
            tickLine={false} 
            axisLine={false} 
            fontWeight={600}
          />
          <YAxis 
            stroke="#cbd5e1" 
            fontSize={11} 
            tickLine={false} 
            axisLine={false} 
            domain={[0, 100]} 
            ticks={[0, 25, 50, 75, 100]}
          />
          <Tooltip 
            cursor={{ fill: '#f1f5f9', opacity: 0.8 }}
            contentStyle={{ backgroundColor: '#ffffff', border: '1px solid #e2e8f0', borderRadius: '8px', color: '#334155', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
            itemStyle={{ fontWeight: 'bold' }}
            formatter={(value) => [`${value}%`, 'Strength']}
          />
          <Bar dataKey="value" radius={[6, 6, 0, 0]} barSize={50} animationDuration={1000}>
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
