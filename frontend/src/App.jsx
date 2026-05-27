import React, { useState } from 'react';
import Navbar from './components/Navbar';
import RecentFraudTransactions from './components/RecentFraudTransactions';
import TransactionReview from './components/TransactionReview';
import { AlertTriangle, ShieldCheck, Activity } from 'lucide-react';

function App() {
  const [selectedTransaction, setSelectedTransaction] = useState(null);

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col font-sans">
      <Navbar />
      
      <main className="flex-1 max-w-7xl w-full mx-auto p-4 md:p-6 lg:p-8 flex flex-col gap-6 mt-4">
        
        {/* Header Section */}
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Command Center</h1>
            <p className="text-muted-foreground mt-1">Real-time fraud detection and monitoring.</p>
          </div>
          
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 bg-card border border-border px-4 py-2 rounded-lg shadow-sm">
              <div className="h-2 w-2 rounded-full bg-green-500 animate-pulse"></div>
              <span className="text-sm font-medium">Pipeline Active</span>
            </div>
          </div>
        </div>

        {/* Dashboard Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 h-full">
          {/* Left Column: Alerts List */}
          <div className="lg:col-span-4 flex flex-col h-[calc(100vh-200px)] min-h-[600px] border border-border bg-card rounded-xl shadow-sm overflow-hidden">
            <div className="p-4 border-b border-border bg-card flex justify-between items-center">
              <h2 className="font-semibold text-lg flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-destructive" />
                Active Alerts
              </h2>
              <span className="bg-destructive/10 text-destructive text-xs px-2 py-1 rounded-full font-bold">
                Live
              </span>
            </div>
            <div className="flex-1 overflow-y-auto p-0">
              <RecentFraudTransactions onTransactionSelect={setSelectedTransaction} selectedId={selectedTransaction?.transaction?.id} />
            </div>
          </div>

          {/* Right Column: Review Details */}
          <div className="lg:col-span-8 flex flex-col h-[calc(100vh-200px)] min-h-[600px] border border-border bg-card rounded-xl shadow-sm overflow-hidden">
             {selectedTransaction ? (
               <TransactionReview transaction={selectedTransaction} onDecision={(txId) => {
                 setSelectedTransaction(null); // Clear selection on decision
               }} />
             ) : (
               <div className="flex flex-col items-center justify-center h-full text-muted-foreground">
                 <ShieldCheck className="w-16 h-16 mb-4 text-muted-foreground/50" />
                 <h3 className="text-xl font-medium text-foreground">No Alert Selected</h3>
                 <p className="max-w-md text-center mt-2">
                   Select a transaction from the live alerts queue to review its details and risk assessment.
                 </p>
               </div>
             )}
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
