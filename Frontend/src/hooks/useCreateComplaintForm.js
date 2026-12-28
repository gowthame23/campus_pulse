import { useEffect, useMemo, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";
import { getApiError } from "../api/axios.js";
import { useAuth } from "../context/AuthContext.jsx";
import { attachmentService } from "../services/attachmentService.js";
import { complaintService } from "../services/complaintService.js";
import { departmentService } from "../services/departmentService.js";
import { locationService } from "../services/locationService.js";

export function useCreateComplaintForm() {
  const { user } = useAuth();
  const [departments, setDepartments] = useState([]);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [affectedModalComplaint, setAffectedModalComplaint] = useState(null);
  const [affectedInfo, setAffectedInfo] = useState("");
  const [toast, setToast] = useState(null);

  const [selectedFiles, setSelectedFiles] = useState([]);
  const [filePreviews, setFilePreviews] = useState([]);
  const [showUrlInput, setShowUrlInput] = useState(false);
  const galleryInputRef = useRef(null);
  const cameraInputRef = useRef(null);

  const navigate = useNavigate();
  const [locSearch, setLocSearch] = useState("");
  const [recentPlaceIds] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("cp_recent_places") || "[]");
    } catch {
      return [];
    }
  });
  const [outsideHostelConfirmed, setOutsideHostelConfirmed] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm({
    defaultValues: { visibility_type: "Public" },
  });

  const selectedDepartmentId = watch("department_id");
  const titleVal = watch("title");
  const locationVal = watch("location_id");
  const visibilityVal = watch("visibility_type");

  useEffect(() => {
    if (user?.location_id && !locationVal) {
      setValue("location_id", user.location_id);
    }
  }, [user, locationVal, setValue]);

  const availableDepartments = useMemo(() => {
    if (!locationVal) return [];

    const allActive = (departments || []).filter(
      (d) => d.active !== false && !d.archived,
    );

    const locObj = (locations || []).find(
      (l) => l.location_id === locationVal || l.name === locationVal,
    );
    if (!locObj) return allActive;

    if (locObj.departments && locObj.departments.length > 0) {
      const locDeptIds = new Set(
        locObj.departments.map((d) => d.department_id || d.id),
      );
      const merged = allActive.filter(
        (d) =>
          locDeptIds.has(d.department_id) ||
          !d.location_ids ||
          d.location_ids.length === 0 ||
          d.location_ids.includes(locObj.location_id) ||
          d.location_ids.includes("ALL"),
      );
      return merged.length > 0 ? merged : allActive;
    }

    const locId = locObj.location_id;
    const filtered = allActive.filter(
      (d) =>
        !d.location_ids ||
        d.location_ids.length === 0 ||
        d.location_ids.includes(locId) ||
        d.location_ids.includes("ALL") ||
        d.location_id === locId,
    );
    return filtered.length > 0 ? filtered : allActive;
  }, [locationVal, departments, locations]);

  useEffect(() => {
    if (selectedDepartmentId && availableDepartments.length > 0) {
      const exists = availableDepartments.some(
        (d) => d.department_id === selectedDepartmentId,
      );
      if (!exists) {
        setValue("department_id", "");
      }
    }
  }, [availableDepartments, selectedDepartmentId, setValue]);

  const selectedLoc = useMemo(() => {
    return (locations || []).find((l) => l.location_id === locationVal);
  }, [locationVal, locations]);

  const locationAccessMode = useMemo(() => {
    if (!selectedLoc) return "everyone";
    if (selectedLoc.complaint_submission_policy)
      return selectedLoc.complaint_submission_policy;
    if (selectedLoc.public_complaint_access)
      return selectedLoc.public_complaint_access;
    const isHostel =
      (selectedLoc.location_type || "").toLowerCase().includes("hostel") ||
      (selectedLoc.name || "").toLowerCase().includes("hostel");
    return isHostel ? "location_only" : "everyone";
  }, [selectedLoc]);

  const isRestrictedLocationOnly = useMemo(() => {
    if (!selectedLoc) return false;
    if (locationAccessMode !== "location_only") return false;

    const userLocId = user?.location_id;
    const userHostel = user?.hostel;
    const userAssigned = Array.isArray(user?.assigned_locations)
      ? user.assigned_locations
      : [];

    const allowed = new Set(
      [userLocId, userHostel, ...userAssigned]
        .filter(Boolean)
        .map((x) => String(x).toLowerCase().trim()),
    );

    const targetId = String(selectedLoc.location_id || "")
      .toLowerCase()
      .trim();
    const targetName = String(selectedLoc.name || "")
      .toLowerCase()
      .trim();

    const isMember =
      (targetId && allowed.has(targetId)) ||
      (targetName && allowed.has(targetName));
    return !isMember;
  }, [selectedLoc, user, locationAccessMode]);

  const isOutsideHostel = useMemo(() => {
    if (!user?.location_id || !locationVal || user.location_id === locationVal)
      return false;
    const userLoc = (locations || []).find(
      (l) => l.location_id === user.location_id,
    );
    if (!userLoc || !selectedLoc) return false;
    const isUserHostel =
      (userLoc.location_type || "").toLowerCase().includes("hostel") ||
      userLoc.name.toLowerCase().includes("hostel");
    const isSelectedHostel =
      (selectedLoc.location_type || "").toLowerCase().includes("hostel") ||
      selectedLoc.name.toLowerCase().includes("hostel");
    return isUserHostel && isSelectedHostel;
  }, [user, locationVal, locations, selectedLoc]);

  const groupedLocations = useMemo(() => {
    const types = [
      "Hostel",
      "Academic Block",
      "Mess",
      "Student Activity Center",
      "Sports Complex",
      "Other / Not Sure",
    ];
    const getLocationType = (loc) => {
      if (loc.location_type) return loc.location_type;
      const name = loc.name.toLowerCase();
      if (name.includes("hostel")) return "Hostel";
      if (name.includes("academic")) return "Academic Block";
      if (name.includes("mess")) return "Mess";
      if (name.includes("activity") || name.includes("sac"))
        return "Student Activity Center";
      if (name.includes("sports")) return "Sports Complex";
      return "Other / Not Sure";
    };

    const s = locSearch.trim().toLowerCase();
    return types
      .map((tp) => {
        const filtered = (locations || []).filter((l) => {
          const matchesType = getLocationType(l) === tp;
          const matchesSearch = !s || l.name.toLowerCase().includes(s);
          return matchesType && matchesSearch;
        });
        return {
          type_name: tp,
          locations: filtered,
        };
      })
      .filter((g) => g.locations.length > 0);
  }, [locations, locSearch]);

  const availableIssues = useMemo(() => {
    if (!locationVal || !selectedDepartmentId) return [];

    const deptObj = availableDepartments.find(
      (d) =>
        d.department_id === selectedDepartmentId ||
        d.id === selectedDepartmentId,
    );
    if (!deptObj) return [];

    return deptObj.complaint_types || [];
  }, [locationVal, selectedDepartmentId, availableDepartments]);

  useEffect(() => {
    async function loadOptions() {
      try {
        const [departmentResponse, locationResponse] = await Promise.all([
          departmentService.list().catch(() => ({ data: [] })),
          locationService.list().catch(() => ({ data: [] })),
        ]);
        setDepartments(departmentResponse.data || []);
        setLocations(locationResponse.data || []);
      } catch (err) {
        setError(getApiError(err, "Unable to load complaint options."));
      } finally {
        setLoading(false);
      }
    }
    loadOptions();
  }, []);

  useEffect(() => {
    if (
      visibilityVal === "Public" &&
      locationVal &&
      titleVal &&
      titleVal.trim().length >= 3
    ) {
      const delayDebounceFn = setTimeout(async () => {
        try {
          const res = await complaintService.suggestions(
            locationVal,
            titleVal.trim(),
          );
          setSuggestions(res.data || []);
        } catch {
          setSuggestions([]);
        }
      }, 300);
      return () => clearTimeout(delayDebounceFn);
    } else {
      setSuggestions([]);
    }
  }, [titleVal, locationVal, visibilityVal]);

  const handleMarkAffectedSubmit = async () => {
    if (!affectedModalComplaint) return;
    try {
      await complaintService.markAffected(affectedModalComplaint.complaint_id, {
        info: affectedInfo,
      });
      setToast({
        type: "success",
        message:
          "Registered as affected student. Affected student count updated!",
      });
      setAffectedModalComplaint(null);
      setAffectedInfo("");
      navigate(`/complaints/${affectedModalComplaint.complaint_id}`);
    } catch (err) {
      setToast({
        type: "error",
        message: getApiError(err, "Could not mark as affected."),
      });
    }
  };

  const handleFileChange = (e) => {
    const files = Array.from(e.target.files || []);
    if (!files.length) return;

    if (selectedFiles.length + files.length > 5) {
      setToast({
        type: "error",
        message: "Maximum of 5 photos allowed per complaint.",
      });
      return;
    }

    const validFiles = [];
    const newPreviews = [...filePreviews];

    files.forEach((file) => {
      if (file.size > 5 * 1024 * 1024) {
        setToast({
          type: "error",
          message: `File "${file.name}" exceeds 5 MB limit.`,
        });
        return;
      }
      const isPdf =
        file.type === "application/pdf" ||
        file.name.toLowerCase().endsWith(".pdf");
      if (!file.type.startsWith("image/") && !isPdf) {
        setToast({
          type: "error",
          message: `File "${file.name}" is not a supported format (JPG, PNG, PDF allowed).`,
        });
        return;
      }
      validFiles.push(file);
      newPreviews.push({
        name: file.name,
        size: (file.size / 1024).toFixed(1) + " KB",
        url: isPdf ? null : URL.createObjectURL(file),
        isPdf,
        file,
      });
    });

    setSelectedFiles((prev) => [...prev, ...validFiles]);
    setFilePreviews(newPreviews);
  };

  const removeFile = (index) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
    setFilePreviews((prev) => prev.filter((_, i) => i !== index));
  };

  const onSubmit = async (values) => {
    setError("");
    if (isRestrictedLocationOnly) {
      setError(
        "This location only accepts complaints from residents or assigned students.",
      );
      return;
    }
    try {
      const isUrgent = !!values.is_urgent;
      const payload = {
        ...values,
        category: values.complaint_type,
        visibility_type: values.visibility_type || "Public",
        priority: isUrgent ? "High" : values.priority || "Normal",
        is_urgent: isUrgent,
        exact_spot: values.exact_spot?.trim() || null,
      };

      try {
        const prev = JSON.parse(
          localStorage.getItem("cp_recent_places") || "[]",
        );
        const next = [
          values.location_id,
          ...prev.filter((id) => id !== values.location_id),
        ].slice(0, 5);
        localStorage.setItem("cp_recent_places", JSON.stringify(next));
      } catch {
        // Ignore storage write failures
      }

      const response = await complaintService.create(payload);
      const complaintId = response.data.complaint_id;

      if (selectedFiles.length > 0) {
        try {
          await attachmentService.upload(
            complaintId,
            selectedFiles,
            "Additional",
          );
        } catch (uploadErr) {
          console.error("Photo upload error:", uploadErr);
        }
      }

      const isOtherLocOrDept =
        values.location_id === "LOC_OTHER" ||
        values.department_id === "DEPT_OTHER" ||
        values.department_id === "DEPT_OTHER_GENERAL";

      navigate(`/complaints/${complaintId}`, {
        state: { isOther: isOtherLocOrDept },
      });
    } catch (err) {
      setError(getApiError(err, "Unable to submit complaint."));
    }
  };

  return {
    user,
    locations,
    loading,
    error,
    setError,
    suggestions,
    affectedModalComplaint,
    setAffectedModalComplaint,
    affectedInfo,
    setAffectedInfo,
    toast,
    setToast,
    filePreviews,
    showUrlInput,
    setShowUrlInput,
    galleryInputRef,
    cameraInputRef,
    locSearch,
    setLocSearch,
    recentPlaceIds,
    outsideHostelConfirmed,
    setOutsideHostelConfirmed,
    register,
    handleSubmit,
    setValue,
    errors,
    isSubmitting,
    selectedDepartmentId,
    locationVal,
    visibilityVal,
    availableDepartments,
    selectedLoc,
    isRestrictedLocationOnly,
    isOutsideHostel,
    groupedLocations,
    availableIssues,
    handleMarkAffectedSubmit,
    handleFileChange,
    removeFile,
    onSubmit,
  };
}
