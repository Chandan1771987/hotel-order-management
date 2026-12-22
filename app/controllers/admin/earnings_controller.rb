require 'csv'

class Admin::EarningsController < Admin::BaseController
  include DateRanged

  before_action :load_report

  def show
    @days = @report.daily
    respond_to do |format|
      format.html
      format.csv { send_data to_csv, filename: "earnings-#{@report.from}-to-#{@report.to}.csv" }
    end
  end

  private

  def to_csv
    CSV.generate do |csv|
      csv << ['Date', 'Orders', 'Items sold', 'Sales', 'Collected', 'Outstanding']
      @days.each do |date, day|
        csv << [date, day.orders, day.items, day.sales.to_d.to_s('F'), day.collected.to_d.to_s('F'), day.outstanding.to_d.to_s('F')]
      end
    end
  end
end
