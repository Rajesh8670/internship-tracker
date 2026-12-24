import { useState } from "react";
import DetailDrawer from "./components/DetailDrawer.jsx";
import Header from "./components/Header.jsx";
import OpportunityBoard from "./components/OpportunityBoard.jsx";
import PageHeading from "./components/PageHeading.jsx";
import SummaryStrip from "./components/SummaryStrip.jsx";
import UndoToast from "./components/UndoToast.jsx";
import useInternships from "./hooks/useInternships.js";
import useListingStatuses from "./hooks/useListingStatuses.js";
import useOpportunityDashboard from "./hooks/useOpportunityDashboard.js";
import useResumeProfile from "./hooks/useResumeProfile.js";

function App() {
  const { listings, updatedAt, dataSource, loading, loadError } = useInternships();
  const {
    savedStates,
    undoAction,
    getStatus,
    getSavedState,
    updateListing,
    changeListingStatus,
    undoStatusChange,
  } = useListingStatuses();
  const { resumeProfile, setResumeProfile } = useResumeProfile();
  const dashboard = useOpportunityDashboard({ listings, savedStates, resumeProfile });
  const [selectedListing, setSelectedListing] = useState(null);
  const [resumeDialogOpen, setResumeDialogOpen] = useState(false);

  function updateResumeProfile(profile) {
    setResumeProfile(profile);
    if (!profile) dashboard.resetMatchControls();
  }

  return (
    <div className="app-shell">
      <Header
        dataSource={dataSource}
        resumeProfile={resumeProfile}
        onProfileChange={updateResumeProfile}
        resumeDialogOpen={resumeDialogOpen}
        onResumeDialogOpenChange={setResumeDialogOpen}
      />

      <main className="dashboard">
        <PageHeading loading={loading} updatedAt={updatedAt} dataSource={dataSource} />

        <SummaryStrip
          listings={listings}
          counts={dashboard.counts}
          highTrustCount={dashboard.highTrustCount}
          sourceCounts={dashboard.sourceCounts}
        />

        <OpportunityBoard
          listings={listings}
          activeStatus={dashboard.activeStatus}
          setActiveStatus={dashboard.setActiveStatus}
          activeView={dashboard.activeView}
          setActiveView={dashboard.setActiveView}
          search={dashboard.search}
          setSearch={dashboard.setSearch}
          sourceFilter={dashboard.sourceFilter}
          setSourceFilter={dashboard.setSourceFilter}
          sourceOptions={dashboard.sourceOptions}
          locationFilter={dashboard.locationFilter}
          setLocationFilter={dashboard.setLocationFilter}
          locationOptions={dashboard.locationOptions}
          remoteCount={dashboard.remoteCount}
          indiaCount={dashboard.indiaCount}
          qualityFilter={dashboard.qualityFilter}
          setQualityFilter={dashboard.setQualityFilter}
          trustFilter={dashboard.trustFilter}
          setTrustFilter={dashboard.setTrustFilter}
          sortBy={dashboard.sortBy}
          setSortBy={dashboard.setSortBy}
          showStrongMatches={dashboard.showStrongMatches}
          setShowStrongMatches={dashboard.setShowStrongMatches}
          hideCaution={dashboard.hideCaution}
          setHideCaution={dashboard.setHideCaution}
          resumeProfile={resumeProfile}
          onOpenResumeProfile={() => setResumeDialogOpen(true)}
          counts={dashboard.counts}
          readyToApplyListings={dashboard.readyToApplyListings}
          visibleListings={dashboard.visibleListings}
          sortedListings={dashboard.sortedListings}
          matchByListing={dashboard.matchByListing}
          trustByListing={dashboard.trustByListing}
          aiVerdicts={dashboard.aiVerdicts}
          getStatus={getStatus}
          onOpenListing={setSelectedListing}
          onStatusChange={changeListingStatus}
          onClearFilters={dashboard.clearFilters}
          loading={loading}
          loadError={loadError}
        />

        <footer className="dashboard-footer">
          <span>Internship Atlas</span>
          <span>
            <span className="footer-green-dot" />
            {dataSource === "local" ? "Offline snapshot" : "Personal tracking stays on this device"}
          </span>
        </footer>
      </main>

      {selectedListing && (
        <DetailDrawer
          listing={selectedListing}
          status={getStatus(selectedListing)}
          savedState={getSavedState(selectedListing)}
          matchDetails={
            resumeProfile ? dashboard.matchByListing.get(selectedListing) : null
          }
          trustResult={dashboard.trustByListing.get(selectedListing)}
          onAiVerificationChange={dashboard.updateAiVerdict}
          onClose={() => setSelectedListing(null)}
          onStatusChange={(status) => changeListingStatus(selectedListing, status)}
          onNotesChange={(notes) => updateListing(selectedListing, { notes })}
        />
      )}
      {undoAction && <UndoToast undoAction={undoAction} onUndo={undoStatusChange} />}
    </div>
  );
}

export default App;
