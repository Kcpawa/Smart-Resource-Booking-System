import { bookingApi } from "../api/bookingApi";
import usePagedList from "./usePagedList";

export default function useBookings(params) {
  return usePagedList(bookingApi.list, params);
}
