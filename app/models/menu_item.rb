class MenuItem < ApplicationRecord
  UNCATEGORISED = 'Uncategorised'

  has_one_attached :avatar
  has_many :orders, dependent: :restrict_with_error

  scope :available, -> { where(available: true) }

  before_validation { self.category = category.to_s.strip.presence || UNCATEGORISED }

  validates :name, presence: true
  validates :price, numericality: { greater_than_or_equal_to: 0 }

  def self.categories
    distinct.order(:category).pluck(:category)
  end

  def web_json
    {id: id,
     text: name
    }
  end
end
