import { useState, useMemo, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom'
import Plot from 'react-plotly.js'
import { format, parseISO, isWithinInterval } from 'date-fns'
import axios from 'axios'
import Select from 'react-select'
import { Transition } from '@headlessui/react'
import ReportsPage from './pages/ReportsPage'
import { RefreshCw } from "lucide-react";
import {
  ChartBarIcon,
  HomeIcon,
  CameraIcon,
  TableCellsIcon,
  Bars3Icon,
  XMarkIcon,
} from '@heroicons/react/24/outline'

function StatCard({ title, value, trend = null }) {
  return (
    <div className="bg-white rounded-lg p-6 shadow-lg border border-gray-100">
      <h3 className="text-sm text-gray-600 font-medium mb-2">{title}</h3>
      <div className="flex items-end space-x-2">
        <div className="text-2xl font-bold text-gray-900">{value}</div>
        {trend && (
          <div
            className={`text-sm ${
              trend > 0 ? 'text-green-500' : 'text-red-500'
            } mb-1`}
          >
            {trend > 0 ? '↑' : '↓'} {Math.abs(trend)}%
          </div>
        )}
      </div>
    </div>
  )
}


const handleAddCamera = async () => {
  if (!newCamName.trim()) return;

  setIsSaving(true);
  try {
    const res = await fetch("/api/cameras", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: newCamName.trim() }),
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    const createdCam = await res.json();
    // update local state so the new camera appears in the selector:
    setCameraOptions((opts) => [...opts, createdCam]);
    setSelectedCams((sel) => [...sel, createdCam.value]);
    setNewCamName("");
  } catch (err) {
    console.error("Failed to save camera", err);
    // you could show a toast here
  } finally {
    setIsSaving(false);
  }
};




function Sidebar({ isOpen, setIsOpen }) {
  const location = useLocation();
  const navigation = [
    { name: 'Dashboard', icon: HomeIcon, path: '/' },
    { name: 'Analytics', icon: ChartBarIcon, path: '/analytics' },
    { name: 'Cameras', icon: CameraIcon, path: '/cameras' },
    { name: 'Reports', icon: TableCellsIcon, path: '/reports' },
  ].map(item => ({
    ...item,
    current: location.pathname === item.path
  }))

  return (
    <>
      <Transition
        show={isOpen}
        enter="transition-opacity duration-300"
        enterFrom="opacity-0"
        enterTo="opacity-100"
        leave="transition-opacity duration-300"
        leaveFrom="opacity-100"
        leaveTo="opacity-0"
      >
        <div 
          className="fixed inset-0 bg-gray-900/50 z-40"
          onClick={() => setIsOpen(false)}
        />
      </Transition>

      <Transition
        show={isOpen}
        enter="transition-transform duration-300 ease-in-out"
        enterFrom="-translate-x-full"
        enterTo="translate-x-0"
        leave="transition-transform duration-300 ease-in-out"
        leaveFrom="translate-x-0"
        leaveTo="-translate-x-full"
        className="fixed inset-y-0 left-0 w-64 bg-white shadow-xl z-50"
      >
        <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200">
          <h2 className="text-xl font-semibold text-gray-800">Vision Dashboard</h2>
          <button
            onClick={() => setIsOpen(false)}
            className="p-2 rounded-md hover:bg-gray-100"
          >
            <XMarkIcon className="w-5 h-5" />
          </button>
        </div>
        <nav className="mt-4">
          {navigation.map((item) => (
            <Link
              key={item.name}
              to={item.path}
              onClick={() => setIsOpen(false)}
              className={`flex items-center px-4 py-3 text-gray-700 hover:bg-gray-100 ${
                item.current ? 'bg-blue-50 text-blue-700' : ''
              }`}
            >
              <item.icon className="w-5 h-5 mr-3" />
              {item.name}
            </Link>
          ))}
        </nav>
      </Transition>
    </>
  )
}

function CameraSourceSelect({ value, onChange, options}) {

  const selectedOptions = value.includes('ALL')
  ? [options[0]]  // Assuming the first option is always "ALL"
  : options.slice(1).filter(opt => value.includes(opt.value));


  const customStyles = {
    control: (base) => ({
      ...base,
      backgroundColor: 'white',
      borderColor: '#E5E7EB',
      '&:hover': {
        borderColor: '#93C5FD',
      },
      boxShadow: 'none',
      position: 'relative',
      zIndex: 30,
    }),
    menu: (base) => ({
      ...base,
      position: 'relative',
      zIndex: 35,
    }),
    option: (base, state) => ({
      ...base,
      backgroundColor: state.isSelected
        ? '#3B82F6'
        : state.isFocused
        ? '#BFDBFE'
        : 'white',
      color: state.isSelected ? 'white' : '#1F2937',
      '&:active': {
        backgroundColor: '#60A5FA',
      },
    }),
    multiValue: (base) => ({
      ...base,
      backgroundColor: '#EFF6FF',
    }),
    multiValueLabel: (base) => ({
      ...base,
      color: '#2563EB',
    }),
    multiValueRemove: (base) => ({
      ...base,
      color: '#2563EB',
      '&:hover': {
        backgroundColor: '#BFDBFE',
        color: '#1E40AF',
      },
    }),
  }

  return (
    <Select
      isMulti
      options={options}
      value={selectedOptions}
      onChange={(selected) => {
        const values = selected.map((opt) => opt.value)
        if (values.includes('ALL')) {
          onChange(['ALL'])
        } else {
          onChange(values)
        }
      }}
      styles={customStyles}
      className="w-full"
      placeholder="Select cameras..."
    />
  )
}


// Main Dashboard Component
function Dashboard() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [cameraOptions, setCameraOptions] = useState([]);
  const [selectedCams, setSelectedCams] = useState(['ALL']);
  const [newCamName, setNewCamName] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [startDate, setStartDate] = useState('');
  const [startTime, setStartTime] = useState('');
  const [endDate, setEndDate] = useState('');
  const [endTime, setEndTime] = useState('');
  const [data, setData] = useState([]);
  const [stats, setStats] = useState({
    totalCount: 0,
    highestCount: 0,
    heightDetectionLog: 'please wait',
    heightCamera: 'finding..',
    TotalEntry: 0,
    TotalExit: 0,
  });

  // Fetch data from API
  const fetchData = async () => {
    try {
      const [dataResponse] = await Promise.all([
        axios.get('/api/data')
      ])
      setData(dataResponse.data)
      const allCams = [...new Set(dataResponse.data.map(item => item.source))];
      const options = [{ value: 'ALL', label: 'All Cameras' }, ...allCams.map(cam => ({ value: cam, label: cam }))];
      setCameraOptions(options);
    } catch (error) {
      console.error('Error fetching data:', error)
    }
  }

  const fetchSummary = async () => {
    try {
      let filter = selectedCams.includes('ALL') 
      ? 'all' 
      : selectedCams[0]
      
      if (selectedCams.length == 0)
        filter = 'all'

      let cam_data = []
      
      if(filter.startsWith('C'))
        cam_data = filter.trim().split(/\s+/); // Split by any whitespace
        filter = cam_data[1]
        console.log('data for check', cam_data); // Verify split result
      const filter2 = '5'
      const [statsResponse] = await Promise.all([
        axios.get('/api/stats', {params :{filter}}),
      ])
      setStats(statsResponse.data)
      
    } catch (error) {
      console.error('Error fetching data:', error)
    }
  }

  // Initial fetch and set up polling
  useEffect(() => {
    fetchData()
    fetchSummary()
    
    const interval = setInterval(fetchData, 60000) // Poll every minute
    return () => clearInterval(interval)
  }, [])

  // Filter data based on selected cameras and date range
  const filteredData = useMemo(() => {
    let filtered = [...data]

    // Filter by camera
    if (!selectedCams.includes('ALL')) {
      filtered = filtered.filter((item) => selectedCams.includes(item.source))
    }

    fetchSummary()

    // Filter by date range
    if (startDate && startTime && endDate && endTime) {
      const startDateTime = new Date(`${startDate}T${startTime}`)
      const endDateTime = new Date(`${endDate}T${endTime}`)

      filtered = filtered.filter((item) => {
        const itemDate = new Date(item.datetime)
        return isWithinInterval(itemDate, {
          start: startDateTime,
          end: endDateTime,
        })
      })
    }

    return filtered
  }, [data, selectedCams, startDate, startTime, endDate, endTime])

  // Prepare data for Plotly
  const plotData = useMemo(() => {
    const sources = [...new Set(filteredData.map((item) => item.source))]
    return sources.map((source) => {
      const sourceData = filteredData.filter((item) => item.source === source)
      return {
        x: sourceData.map((item) =>
          format(new Date(item.datetime), 'MMM dd HH:mm'),
        ),
        y: sourceData.map((item) => item.count),
        type: 'scatter',
        mode: 'lines',
        name: source,
        fill: 'tonexty',
        line: {
          width: 3,
          shape: 'spline',
        },
        hovertemplate:
          '<b>%{text}</b><br>' + 'Count: %{y}<br>' + 'Time: %{x}<extra></extra>',
        text: Array(sourceData.length).fill(source),
      }
    })
  }, [filteredData])

  const plotLayout = {
    autosize: true,
    margin: { l: 50, r: 20, t: 30, b: 50 },
    xaxis: {
      title: 'Time',
      showgrid: true,
      gridcolor: 'rgba(0,0,0,0.05)',
      zeroline: false,
    },
    yaxis: {
      title: 'Count',
      showgrid: true,
      gridcolor: 'rgba(0,0,0,0.05)',
      zeroline: false,
    },
    showlegend: true,
    legend: {
      orientation: 'h',
      yanchor: 'bottom',
      y: -0.2,
      xanchor: 'center',
      x: 0.5,
    },
    plot_bgcolor: 'white',
    paper_bgcolor: 'white',
    hovermode: 'x unified',
    font: {
      family: 'system-ui, -apple-system, sans-serif',
    },
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Sidebar isOpen={sidebarOpen} setIsOpen={setSidebarOpen} />
      
      {/* Main content */}
      <div className="min-h-screen lg:ml-0 transition-all duration-300">
        {/* Header */}
        <div className="bg-white border-b border-gray-200 sticky top-0 z-30">
          <div className="px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between h-16">
              <button
                onClick={() => setSidebarOpen(true)}
                className="p-2 rounded-md hover:bg-gray-100"
              >
                <Bars3Icon className="w-6 h-6" />
              </button>
              <h1 className="text-xl font-semibold text-gray-900">
                Computer Vision Dashboard
              </h1>
              <div className="w-6" /> {/* Spacer for alignment */}
            </div>
          </div>
        </div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* Stats Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            <StatCard
              title="TOTAL DETECTIONS"
              value={stats.totalCount}
              trend={stats.totalTrend}
            />
            <StatCard title="PEAK COUNT" value={stats.highestCount} />
            
            
            <StatCard title="PEAK CAMERA" value={stats.heightCamera} />

            <StatCard title="PEAK TIME" value={new Date(stats.heightDetectionLog).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })} />

            <StatCard title="Total Entry" value={stats.TotalEntry} />


            <StatCard title="Total Exit" value={stats.TotalExit} />
          </div>

          {/* Controls */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 mb-8">
            {/* Camera Selection */}
            <div className="bg-white p-6 rounded-lg shadow-lg border border-gray-100">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                Camera Sources
              </h2>
              <div className="relative">
                <CameraSourceSelect
                  value={selectedCams}
                  options={cameraOptions}
                  onChange={setSelectedCams}
                />
              </div>

            {/* New input + button section */}
            <div className="mt-4 flex space-x-2">
                    <input
                      type="text"
                      className="flex-1 border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                      placeholder="Enter camera name"
                      value={newCamName}
                      onChange={(e) => setNewCamName(e.target.value)} 
                      disabled={isSaving}
                    />
                    <button
                      type="button"
                      className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
                      onClick={handleAddCamera}
                      disabled={isSaving}
                    >
                     {isSaving ? (
                        // spinning icon animation
                        <motion.div
                          animate={{ rotate: 360 }}
                          transition={{ repeat: Infinity, duration: 1, ease: "linear" }}
                        >
                          <RefreshCw size={20} />
                        </motion.div>
                      ) : (
                        "Add"
                      )}
                    </button>

              </div>     

            </div>

            

            {/* Time Range */}
            <div className="lg:col-span-2 bg-white p-6 rounded-lg shadow-lg border border-gray-100">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                Time Range
              </h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Start Date
                  </label>
                  <input
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Start Time
                  </label>
                  <input
                    type="time"
                    value={startTime}
                    onChange={(e) => setStartTime(e.target.value)}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    End Date
                  </label>
                  <input
                    type="date"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    End Time
                  </label>
                  <input
                    type="time"
                    value={endTime}
                    onChange={(e) => setEndTime(e.target.value)}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Chart */}
          <div className="bg-white p-6 rounded-lg shadow-lg border border-gray-100 mb-8">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              Detection Trends
            </h2>
            <div className="h-[400px] w-full">
              <Plot
                data={plotData}
                layout={plotLayout}
                config={{
                  responsive: true,
                  displayModeBar: true,
                  displaylogo: false,
                  modeBarButtonsToRemove: [
                    'select2d',
                    'lasso2d',
                    'autoScale2d',
                  ],
                }}
                style={{ width: '100%', height: '100%' }}
                useResizeHandler={true}
              />
            </div>
          </div>

          {/* Table */}
          <div className="bg-white rounded-lg shadow-lg border border-gray-100 overflow-hidden">
            <div className="p-6 border-b border-gray-100">
              <h2 className="text-lg font-semibold text-gray-900">
                Detection Log
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Source
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Count
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Date/Time
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {filteredData.map((item) => (
                    <tr key={item.id} className="hover:bg-gray-50">
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 font-medium">
                        {item.source}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {item.count}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {format(new Date(item.datetime), 'dd.MM.yyyy h:mm a')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

// Main App Component with Routing
function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={
          <div className="min-h-screen bg-gray-50">
            <Dashboard />
          </div>
        } />
        <Route path="/reports" element={
          <div className="min-h-screen bg-gray-50">
            <Sidebar isOpen={false} setIsOpen={() => {}} />            
            <ReportsPage />
          </div>
        } />
        {/* Add other routes as needed */}
      </Routes>
    </Router>
  );
}

export default App